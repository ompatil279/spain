#include "UrbanPedestrian.h"
#include "ShopStaff.hpp"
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

void AUrbanPedestrian::Pose(double TravelCm,int32 Id)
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
    const double HipZ = 87.+2.*FMath::Cos(2.*Phase);
    Segment(0,FVector(0,0,HipZ+5),FVector(3,0,HipZ+49),16);
    Segment(1,FVector(4,0,HipZ+66),FVector(4,0,HipZ+79),10);
    Segment(2,FVector(0,-8,HipZ),FVector(0,8,HipZ),12);
    for (int32 Side=0; Side<2; ++Side)
    {
        const int32 I = 3+Side*5;
        const double S = Side==0 ? -1. : 1.;
        const double T = Phase+Side*PI;
        const double Stride = FMath::Sin(T);
        const FVector Hip(0,9*S,HipZ);
        const FVector Foot(31*Stride,10*S,7+9*FMath::Max(0.,FMath::Cos(T)));
        const FVector Leg = Foot-Hip;
        const double Bend = FMath::Sqrt(FMath::Max(0.,45.*45.-Leg.SizeSquared()*.25));
        const FVector Knee = (Hip+Foot)*.5+FVector(-Leg.Z,0,Leg.X).GetSafeNormal()*Bend;
        Segment(I,Hip,Knee,8);
        Segment(I+1,Knee,Foot,6);
        Segment(I+2,Foot+FVector(-6,0,-2),Foot+FVector(12,0,-2),5);
        const FVector Shoulder(3,18*S,HipZ+48);
        const FVector Elbow = Shoulder+FVector(-12*Stride,4*S,-27);
        Segment(I+3,Shoulder,Elbow,6);
        Segment(I+4,Elbow,Elbow+FVector(9-10*Stride,0,-23),5);
    }
}

void AUrbanPedestrian::PoseStaff(UrbanX::Counter Counter,UrbanX::Service Phase,int64 Tick,double Blend)
{
    const auto P = UrbanX::staffPose(Counter,Phase,Tick,Blend);
    SetActorHiddenInGame(!P.visible);
    if (!P.visible) return;
    if (!bTinted) Pose(0,Counter==UrbanX::Counter::Cafe ? 1 : 2);
    const double HipZ=87.;
    Segment(0,FVector(0,0,92),FVector(3,0,136),16);
    Segment(1,FVector(4,0,153),FVector(4,0,166),10);
    Segment(2,FVector(0,-8,HipZ),FVector(0,8,HipZ),12);
    for (int32 Side=0;Side<2;++Side)
    {
        const int32 I=3+Side*5;
        const double S=Side==0 ? -1. : 1.;
        const FVector Foot(0,10*S,7),Knee(6,9*S,47);
        Segment(I,FVector(0,9*S,HipZ),Knee,8);
        Segment(I+1,Knee,Foot,6);
        Segment(I+2,Foot+FVector(-6,0,-2),Foot+FVector(12,0,-2),5);
        const FVector Elbow(P.elbow[Side].x,P.elbow[Side].y,P.elbow[Side].z);
        const FVector Hand(P.hand[Side].x,P.hand[Side].y,P.hand[Side].z);
        Segment(I+3,FVector(3,18*S,135),Elbow,6);
        Segment(I+4,Elbow,Hand,5);
    }
}
