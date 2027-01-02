#include "UrbanPedestrian.h"
#include "ShopStaff.hpp"
#include "PlazaGait.hpp"
#include "WalkerAttention.hpp"
#include "UrbanGreyTile.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/Pawn.h"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AUrbanPedestrian::AUrbanPedestrian()
{
    SetActorEnableCollision(false);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Root")));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Ball(TEXT("/Engine/BasicShapes/Sphere.Sphere"));
    for (int32 I=0; I<13; ++I)
    {
        auto* Part = CreateDefaultSubobject<UStaticMeshComponent>(FName(*FString::Printf(TEXT("Part%d"),I)));
        Part->SetupAttachment(GetRootComponent());
        Part->SetStaticMesh(Ball.Object);
        Part->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Part->SetCanEverAffectNavigation(false);
        Parts.Add(Part);
    }
}

void AUrbanPedestrian::Segment(int32 Index,FVector A,FVector B,double Radius)
{
    auto* Part = Parts[Index];
    Part->SetRelativeLocationAndRotation((A+B)*.5,(B-A).Rotation());
    Part->SetRelativeScale3D(FVector((B-A).Size()+Radius,2*Radius,2*Radius)/100.);
}

void AUrbanPedestrian::Pose(double TravelCm,int32 Id,double GaitWeight,const UrbanX::WalkerAttention* Attention)
{
    if (!bTinted)
    {
        const FLinearColor Coat = Id%2 ? FLinearColor(.17f,.34f,.41f) : FLinearColor(.64f,.29f,.08f);
        for (int32 I=0; I<Parts.Num(); ++I)
        {
            const bool Upper = I==0 || (I>=3 && (I-3)%5>=3);
            if (auto* Mat = Parts[I]->CreateDynamicMaterialInstance(0))
                Mat->SetVectorParameterValue(TEXT("Color"),I==1 ? FLinearColor(.43f,.26f,.17f) :
                    Upper ? Coat : FLinearColor(.055f,.073f,.095f));
        }
        bTinted = true;
    }
    const double Phase = TravelCm*(2.*PI/136.) + (Id%2)*PI;
    // Only regular plaza walkers request terrain-aware placement.
    const bool bPlaza=GaitWeight>=0.;
    UrbanX::PlazaGait Gait;
    double Ground[2]={0.,0.};
    if (bPlaza)
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_PlazaFeet);
        Gait=UrbanX::PlazaGait::sample(TravelCm,Id,GaitWeight);
        FCollisionQueryParams Query;
        if (const auto* Pawn=UGameplayStatics::GetPlayerPawn(this,0)) Query.AddIgnoredActor(Pawn);
        const FVector Up(0,0,16);
        for (int32 Side=0;Side<2;++Side)
        {
            const FVector Local(Gait.feet[Side].forward,Side==0 ? -10. : 10.,0);
            const FVector At=GetActorTransform().TransformPositionNoScale(Local);
            FHitResult Hit;
            if (!GetWorld()->LineTraceSingleByChannel(Hit,At+Up,At-Up,ECC_Visibility,Query)) continue;
            const auto* Tile=Cast<AUrbanGreyTile>(Hit.GetActor());
            if (Tile && !Tile->bShells && Hit.ImpactNormal.Z>=.8)
                Ground[Side]=UrbanX::PlazaGait::ground(Hit.ImpactPoint.Z-At.Z);
        }
    }
    if (bPlaza && TrySkin(Id,Gait,Ground[0],Ground[1],GaitWeight,Attention)) return;
    ShowSkin(false);
    const double HipZ=bPlaza ? Gait.pelvis(Ground[0],Ground[1]) : 87.+2.*FMath::Cos(2.*Phase);
    Segment(0,FVector(0,0,HipZ+5),FVector(3,0,HipZ+(bPlaza ? 59. : 49.)),16);
    Segment(1,FVector(4,0,HipZ+66),FVector(4,0,HipZ+79),10);
    Segment(2,FVector(0,-8,HipZ),FVector(0,8,HipZ),12);
    for (int32 Side=0; Side<2; ++Side)
    {
        const int32 I = 3+Side*5;
        const double S = Side==0 ? -1. : 1.;
        const double T = Phase+Side*PI;
        const double Stride=bPlaza ? Gait.feet[Side].forward/31. : FMath::Sin(T);
        const FVector Hip(0,9*S,HipZ);
        const double Lift=bPlaza ? Gait.feet[Side].lift+Ground[Side] : 9*FMath::Max(0.,FMath::Cos(T));
        const FVector Foot(31*Stride,10*S,7+Lift);
        const FVector Leg = Foot-Hip;
        const double Bend = FMath::Sqrt(FMath::Max(0.,45.*45.-Leg.SizeSquared()*.25));
        const FVector Knee = (Hip+Foot)*.5+FVector(-Leg.Z,0,Leg.X).GetSafeNormal()*Bend;
        Segment(I,Hip,Knee,8);
        Segment(I+1,Knee,Foot,6);
        Segment(I+2,Foot+FVector(-6,0,-2),Foot+FVector(12,0,-2),5);
        const FVector Shoulder(3,(bPlaza ? 16. : 18.)*S,HipZ+48);
        const double Beat=Attention && Side==(Id&1) ? Attention->beat : 0.;
        const FVector Elbow = Shoulder+FVector(-12*Stride*(1.-Beat)+7*Beat,4*S,-27+Beat);
        const FVector Wrist=FMath::Lerp(FVector(9-10*Stride,0,-23),FVector(21,0,13),Beat);
        Segment(I+3,Shoulder,Elbow,6);
        Segment(I+4,Elbow,Elbow+Wrist,5);
    }
}

void AUrbanPedestrian::PoseStaff(UrbanX::Counter Counter,UrbanX::Service Phase,int64 Tick,double Blend)
{
    ShowSkin(false);
    const auto P = UrbanX::staffPose(Counter,Phase,Tick,Blend);
    SetActorHiddenInGame(!P.visible);
    if (!P.visible) return;
    if (!bTinted) Pose(0,Counter==UrbanX::Counter::Cafe ? 1 : 2);
    const auto PartsPose=UrbanX::staffSegments(P);
    for (int32 I=0;I<int32(PartsPose.size());++I)
    {
        const auto& S=PartsPose[I];
        Segment(I,FVector(S.a.x,S.a.y,S.a.z),FVector(S.b.x,S.b.y,S.b.z),S.radius);
    }
}
