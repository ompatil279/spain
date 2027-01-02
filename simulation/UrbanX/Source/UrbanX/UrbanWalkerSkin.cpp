#include "UrbanPedestrian.h"
#include "WalkerRig.hpp"
#include "UrbanWorld.h"
#include "Engine/World.h"
#include "Components/PoseableMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/SkeletalMesh.h"
#include "Misc/PackageName.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"

struct FUrbanSkinBinding
{
    using Rig=UrbanX::WalkerRig;
    FTransform Rest[Rig::count];
    FName Names[Rig::count];
    Rig Bind;
    FVector Forward,Right;
    bool bMirrored=false;
    int32 BoneCount=Rig::count;

    FVector Position(UrbanX::RigPoint P) const
    {
        return P.x*Forward+P.y*Right+P.z*FVector::UpVector;
    }

    bool Initialize(USkeletalMesh* Mesh,int32 Variant)
    {
        Bind=Rig::solve(Variant,{},0,0,true);
        const auto& Skeleton=Mesh->GetRefSkeleton();
        const auto& Local=Skeleton.GetRefBonePose();
        // Permit legacy body-only packs. Reject partially upgraded rigs.
        int32 FaceBones=0;
        for (int32 I=Rig::bodyCount;I<Rig::count;++I)
            if (Skeleton.FindBoneIndex(FName(UTF8_TO_TCHAR(Bind.bones[I].name)))!=INDEX_NONE) ++FaceBones;
        if (!FaceBones) BoneCount=Rig::bodyCount;
        else if (FaceBones!=Rig::count-Rig::bodyCount) return false;
        int32 Indices[Rig::count];
        for (int32 I=0;I<BoneCount;++I)
        {
            const auto& Link=Bind.bones[I];
            Names[I]=FName(UTF8_TO_TCHAR(Link.name));
            const int32 Index=Skeleton.FindBoneIndex(Names[I]);
            if (Index==INDEX_NONE) return false;
            Indices[I]=Index;
            if (Link.parent>=0 && Skeleton.GetParentIndex(Index)!=Indices[Link.parent]) return false;
            Rest[I]=Local[Index];
            for (int32 J=Skeleton.GetParentIndex(Index);J!=INDEX_NONE;J=Skeleton.GetParentIndex(J))
                Rest[I]=Rest[I]*Local[J];
            if (Rest[I].ContainsNaN() || !Rest[I].GetScale3D().Equals(FVector::OneVector,.001)) return false;
        }
        // Resolve the FBX horizontal axes from the head offset and hip span.
        Forward=(Rest[4].GetTranslation()-Rest[3].GetTranslation()).GetSafeNormal2D();
        Right=(Rest[11].GetTranslation()-Rest[5].GetTranslation()).GetSafeNormal2D();
        if (Forward.IsNearlyZero() || Right.IsNearlyZero() ||
            FMath::Abs(FVector::DotProduct(Forward,Right))>.001) return false;
        bMirrored=FVector::CrossProduct(Forward,Right).Z<0;
        for (int32 I=0;I<BoneCount;++I)
            if (!Rest[I].GetTranslation().Equals(Position(Bind.bones[I].head),.1)) return false;
        return true;
    }

    void Apply(UPoseableMeshComponent& Component,int32 Id,UrbanX::PlazaGait Gait,
               double Left,double RightHeight,UrbanX::WalkerMotion Motion) const
    {
        if (bMirrored)
        {
            Swap(Gait.feet[0],Gait.feet[1]);
            Swap(Left,RightHeight);
        }
        auto LocalMotion=Motion;
        if (bMirrored)
        {
            LocalMotion.yaw=-LocalMotion.yaw;
            LocalMotion.gesture=-LocalMotion.gesture;
        }
        const auto Pose=Rig::solve(Id,Gait,Left,RightHeight,false,LocalMotion);
        FQuat HeadRotation=FQuat::Identity;
        for (int32 I=0;I<BoneCount;++I)
        {
            const auto& P=Pose.bones[I];
            FQuat Delta=HeadRotation;
            if (I<Rig::bodyCount)
            {
                const auto& B=Bind.bones[I];
                Delta=FQuat::FindBetweenNormals(
                    (Position(B.tail)-Position(B.head)).GetSafeNormal(),
                    (Position(P.tail)-Position(P.head)).GetSafeNormal());
                if (I==4)
                {
                    Delta=FQuat(FVector::UpVector,Motion.yaw)*Delta;
                    HeadRotation=Delta;
                }
            }
            Component.SetBoneTransformByName(Names[I],
                FTransform(Delta*Rest[I].GetRotation(),Position(P.head)),EBoneSpaces::ComponentSpace);
        }
    }
};

void AUrbanPedestrian::ShowSkin(bool Enabled)
{
    if (!Skin || Skin->IsVisible()==Enabled) return;
    Skin->SetVisibility(Enabled);
    for (auto& Part:Parts) Part->SetVisibility(!Enabled);
}

bool AUrbanPedestrian::TrySkin(int32 Id,const UrbanX::PlazaGait& Gait,double Left,double Right,double GaitWeight,
                               const UrbanX::WalkerAttention* Attention)
{
    TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_WalkerSkin);
    const int32 Variant=Id%3;
    if (TriedVariant!=Variant)
    {
        TriedVariant=Variant;
        Binding.Reset();
        const FString Path=FString::Printf(TEXT("/Game/UrbanX/Walkers/V%d/SK_Walker%d"),Variant,Variant);
        if (!FPackageName::DoesPackageExist(Path)) return false;
        auto* Mesh=LoadObject<USkeletalMesh>(nullptr,*(Path+TEXT(".")+FPackageName::GetShortName(Path)));
        auto Candidate=MakeShared<FUrbanSkinBinding>();
        if (!Mesh || !Candidate->Initialize(Mesh,Variant))
        {
            UE_LOG(LogTemp,Warning,TEXT("URBANX rejected incompatible walker %s"),*Path);
            return false;
        }
        if (!Skin)
        {
            Skin=NewObject<UPoseableMeshComponent>(this);
            Skin->SetupAttachment(GetRootComponent());
            Skin->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Skin->SetCanEverAffectNavigation(false);
            Skin->SetVisibility(false);
            Skin->RegisterComponent();
        }
        Skin->SetSkinnedAssetAndUpdate(Mesh,true);
        Skin->SetRelativeRotation(Candidate->Forward.Rotation().Quaternion().Inverse());
        Binding=Candidate;
    }
    if (!Binding || !Skin) return false;
    const auto* City=GetWorld()->GetSubsystem<UUrbanWorld>();
    const auto Motion=City ? UrbanX::WalkerMotion::sample(Id,City->SimulationTick(),City->SimulationBlend(),GaitWeight,
                                                       Attention ? *Attention : UrbanX::WalkerAttention{})
                           : UrbanX::WalkerMotion{};
    Binding->Apply(*Skin,Id,Gait,Left,Right,Motion);
    ShowSkin(true);
    return true;
}
