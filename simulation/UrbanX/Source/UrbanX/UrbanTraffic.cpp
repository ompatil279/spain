#include "UrbanTraffic.h"
#include "UrbanStreetSound.h"
#include "Kismet/GameplayStatics.h"
#include "GameFramework/Pawn.h"
#include "GameFramework/Character.h"
#include "Components/CapsuleComponent.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "UrbanWorld.h"
#include "UrbanPedestrian.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "UrbanGreyTile.h"
#include "Async/Async.h"
#include "Components/StaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "UObject/ConstructorHelpers.h"
#include "Replay.hpp"
#include "DetailBands.hpp"
#include "ProfilingDebugging/CpuProfilerTrace.h"
#include "PlazaCrowd.hpp"

struct FUrbanClips : UrbanX::Replay
{
    UrbanX::Plaza Plaza;
    UrbanX::PlazaRoutes Routes;
    UrbanX::PlazaCrowd Crowd;
};

struct FTrafficLoad
{
    TFuture<TUniquePtr<FUrbanClips>> Pending;
    TUniquePtr<FUrbanClips> Ready;
};

AUrbanVehicle::AUrbanVehicle()
{
    SetActorEnableCollision(false);
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("VehicleRoot")));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Box(TEXT("/Engine/BasicShapes/Cube.Cube"));
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cylinder(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> Mat(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
    Paint = Mat.Object;
    auto Part = [this](FName Name,UStaticMesh* Shape)
    {
        auto* Component = CreateDefaultSubobject<UStaticMeshComponent>(Name);
        Component->SetupAttachment(GetRootComponent());
        Component->SetStaticMesh(Shape);
        Component->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Component->SetCanEverAffectNavigation(false);
        return Component;
    };
    Body = Part(TEXT("Body"),Box.Object);
    Cabin = Part(TEXT("Cabin"),Box.Object);
    for (int32 I=0; I<4; ++I)
    {
        Wheels.Add(Part(FName(*FString::Printf(TEXT("Tyre%d"),I)),Cylinder.Object));
        Lamps.Add(Part(FName(*FString::Printf(TEXT("Lamp%d"),I)),Box.Object));
    }
}

void AUrbanVehicle::Display(int32 Kind,double Length,double Travel,double Steer,int32 Flags)
{
    const bool Narrow = Kind>=3 && Kind<=5;
    const bool Large = Kind==7 || Kind==8;
    const double Width = Narrow ? 46. : Large ? 235. : 174.;
    const double Radius = Large ? 48. : Narrow ? 30. : 33.;
    if (LastKind!=Kind)
    {
        LastKind = Kind;
        auto Tint = [this](UStaticMeshComponent* Component,FLinearColor Color)
        {
            if (auto* M = Component->CreateDynamicMaterialInstance(0,Paint))
                M->SetVectorParameterValue(TEXT("Color"),Color);
        };
        Body->SetRelativeLocation(FVector(0,0,Radius+30));
        Body->SetRelativeScale3D(FVector(Length,Width,60)/100.);
        Cabin->SetRelativeLocation(FVector(0,0,Radius+(Large ? 142 : 87)));
        Cabin->SetRelativeScale3D(FVector(Length*(Large?.95:.61),Width*.94,Large?164.:54.)/100.);
        Tint(Body,Kind==2 ? FLinearColor(1,.63f,.01f) : Kind==9 ? FLinearColor::White : FLinearColor(.15f,.22f,.29f));
        Tint(Cabin,Kind==2 ? FLinearColor::Black : FLinearColor(.09f,.15f,.21f));
        for (int32 I=0; I<4; ++I)
        {
            const double X = I<2 ? 1 : -1;
            const double Y = I%2 ? 1 : -1;
            Wheels[I]->SetVisibility(!Narrow || I%2==0);
            Wheels[I]->SetRelativeLocation(FVector(X*Length*.32,Narrow?0.:Y*Width*.47,Radius));
            Wheels[I]->SetRelativeScale3D(FVector(Radius*2,Radius*2,Narrow?9.:21.)/100.);
            Tint(Wheels[I],FLinearColor(.015f,.015f,.015f));
            Lamps[I]->SetRelativeLocation(FVector(X*Length*.5,Y*Width*.35,Radius+40));
            Lamps[I]->SetRelativeScale3D(FVector(.05,.17,.11));
            Tint(Lamps[I],I<2 ? FLinearColor::White : FLinearColor::Red);
        }
    }
    for (int32 I=0; I<4; ++I)
    {
        const FQuat Rolling(FVector::RightVector,Travel/Radius);
        const FQuat Steering(FVector::UpVector,FMath::DegreesToRadians(I<2?Steer:0.));
        Wheels[I]->SetRelativeRotation(Steering*Rolling*FRotator(0,0,90).Quaternion());
        Lamps[I]->SetVisibility((Flags & (I<2 ? 16 : 8))!=0);
    }
}

AUrbanTraffic::AUrbanTraffic()
{
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickGroup = TG_PostPhysics;
    StreetSound = CreateDefaultSubobject<UUrbanStreetSound>(TEXT("StreetSound"));
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("Replay")));
}

void AUrbanTraffic::BeginPlay()
{
    Super::BeginPlay();
    Pool.SetNum(32);
    Pedestrians.SetNum(32);
    Load = MakeShared<FTrafficLoad>();
    const bool Protected = FParse::Param(FCommandLine::Get(),TEXT("UrbanProtected"));
    const FString Root = FPaths::ProjectContentDir()/(Protected ? TEXT("UrbanXData/Protected") : TEXT("UrbanXData/Traffic"));
    const FString PlazaPath = FPaths::ProjectContentDir()/TEXT("UrbanXData/Plaza.uxpeople");
    Load->Pending = Async(EAsyncExecution::ThreadPool,[Root,Protected,PlazaPath]() -> TUniquePtr<FUrbanClips>
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_ReplayLoad);
        auto Clip = MakeUnique<FUrbanClips>();
        for (int32 I=0; I<(Protected ? 4 : 5); ++I)
        {
            const FString Path = Root/FString::Printf(TEXT("%d.uxtraffic"),I);
            TArray<uint8> Bytes;
            {
                TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_ReadTraffic);
                if (!FFileHelper::LoadFileToArray(Bytes,*Path) || Bytes.IsEmpty()) return nullptr;
            }
            TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_DecodeTraffic);
            if (!Clip->append(std::string_view(reinterpret_cast<const char*>(Bytes.GetData()),Bytes.Num())))
                return nullptr;
        }
        if (Clip->size()!=(Protected ? 2196u : 2803u)) return nullptr;
        TArray<uint8> People;
        {
            TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_ReadPlaza);
            if (!FFileHelper::LoadFileToArray(People,*PlazaPath) || People.IsEmpty()) return nullptr;
        }
        TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_DecodePlaza);
        if (!Clip->Plaza.load(std::string_view(reinterpret_cast<const char*>(People.GetData()),People.Num())))
            return nullptr;
        if (!Clip->Routes.build(Clip->Plaza)) return nullptr;
        return Clip;
    });
}

bool AUrbanTraffic::Support(const FVector& At,FVector& Hit,bool Plaza) const
{
    FHitResult Result;
    const FVector Up(0,0,2500);
    FCollisionQueryParams Query;
    if (Plaza) Query.AddIgnoredActor(UGameplayStatics::GetPlayerPawn(this,0));
    if (!GetWorld()->LineTraceSingleByChannel(Result,At+Up,At-Up,ECC_Visibility,Query)) return false;
    auto* Tile = Cast<AUrbanGreyTile>(Result.GetActor());
    if (!Tile || Tile->bShells || (!Plaza && !Tile->bRoads)) return false;
    Hit = Result.ImpactPoint;
    return true;
}

void AUrbanTraffic::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    if (!Load || !City) return;
    if (!Load->Ready)
    {
        if (!Load->Pending.IsReady()) return;
        Load->Ready = Load->Pending.Get();
        if (!Load->Ready)
        {
            UE_LOG(LogUrbanX,Error,TEXT("Invalid traffic clip"));
            Load.Reset();
            return;
        }
    }
    const auto Frame = [&]() {
        TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_TrafficSample);
        return Load->Ready->sample(City->SimulationTick(),City->SimulationBlend());
    }();
    City->SignalState = FString::Printf(TEXT("Synthetic   Arago %s   Bruc %s"),
        UTF8_TO_TCHAR(Frame.lights[0].c_str()),UTF8_TO_TCHAR(Frame.lights[1].c_str()));
    const APawn* Listener = UGameplayStatics::GetPlayerPawn(this,0);
    for (auto& Count : City->ActorBands) Count=0;
    City->CrowdCount=0;
    const FVector Origin = Listener ? Listener->GetActorLocation() : FVector::ZeroVector;
    const auto Record = [&](const FVector& Position,bool WalkingActor) {
        ++City->ActorBands[UrbanX::detailBand(FVector::DistSquared2D(Position,Origin))];
        if (WalkingActor) ++City->CrowdCount;
    };
    double Nearest = 12000;
    FVector Motor=FVector::ZeroVector, Velocity=FVector::ZeroVector;
    uint32 Active = 0;
    uint32 Walking = 0;
    for (const auto& P : Frame.actors)
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_TrafficActor);
        if (P.kind==10)
        {
            FVector Floor;
            if (!Support(FVector(P.north,P.east,0),Floor)) continue;
            const int32 Index = P.id-32;
            auto& Person = Pedestrians[Index];
            if (!Person) Person = GetWorld()->SpawnActor<AUrbanPedestrian>();
            if (!Person) continue;
            Person->SetActorLocationAndRotation(Floor,FRotator(0,P.yaw,0));
            Person->Pose(P.distance,P.id);
            Record(Floor,true);
            Walking |= 1u<<Index;
            continue;
        }
        const FVector Forward = FRotator(0,P.yaw,0).Vector();
        const FVector Center = FVector(P.north,P.east,0)-Forward*(P.length*.5);
        FVector Front,Rear;
        if (!Support(Center+Forward*(P.length*.32),Front) ||
            !Support(Center-Forward*(P.length*.32),Rear)) continue;
        auto& Vehicle = Pool[P.id];
        if (!Vehicle) Vehicle = GetWorld()->SpawnActor<AUrbanVehicle>();
        if (!Vehicle) continue;
        Vehicle->SetActorLocationAndRotation((Front+Rear)*.5,(Front-Rear).Rotation());
        Record(Center,false);
        Vehicle->Display(P.kind,P.length,P.distance,P.steering,P.flags);
        if (Listener && P.kind!=5)
        {
            const double Gap = FVector::Dist2D(Center,Listener->GetActorLocation());
            if (Gap<Nearest)
            {
                Nearest=Gap;
                Motor=Vehicle->GetActorLocation()+FVector(0,0,75);
                Velocity=Forward*P.speed;
            }
        }
        Active |= 1u<<P.id;
    }
    StreetSound->UpdateListener(*City,Motor,Velocity,Nearest<12000);
    const auto PlazaFrame = [&]() {
        TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_PlazaSample);
        // Stress-only replays start after the previous plaza population has cleared.
        const int64 TickIndex = City->SimulationTick();
        if (City->bWetNightProfile)
            return Load->Ready->Plaza.sample(TickIndex%1200,City->SimulationBlend());

        TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_PlazaSpacing);
        UrbanX::PlazaVisitor Visitor;
        // Use the physical character even while looking through another lens.
        if (const auto* Character=UGameplayStatics::GetPlayerCharacter(this,0))
        {
            const auto* Movement=Character->GetCharacterMovement();
            if (Movement && Movement->IsMovingOnGround())
            {
                const FVector Feet=Character->GetActorLocation()-
                    FVector(0,0,Character->GetCapsuleComponent()->GetScaledCapsuleHalfHeight());
                FVector Surface;
                if (Feet.Y>=-2550 && Feet.Y<=0 && FMath::Abs(Feet.X)<=1150 &&
                    Support(Feet,Surface,true) && FMath::Abs(Feet.Z-Surface.Z)<90)
                    Visitor={Feet.Y,Feet.X,true};
            }
        }
        const auto Sight=[this](double East,double North,double TargetEast,double TargetNorth)
        {
            TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_PlazaSight);
            FVector From,To;
            if (!Support(FVector(North,East,0.),From,true) ||
                !Support(FVector(TargetNorth,TargetEast,0.),To,true)) return false;
            // Test the line between standing eye heights above each floor.
            // Ignore the player capsule so it cannot block its own endpoint.
            const FVector Height(0.,0.,158.);
            FCollisionQueryParams Query;
            if (const auto* Pawn=UGameplayStatics::GetPlayerPawn(this,0)) Query.AddIgnoredActor(Pawn);
            return !GetWorld()->LineTraceTestByChannel(From+Height,To+Height,ECC_Visibility,Query);
        };
        return Load->Ready->Crowd.sample(Load->Ready->Routes,TickIndex,City->SimulationBlend(),Visitor,Sight);
    }();
    for (const auto& P : PlazaFrame.actors)
    {
        TRACE_CPUPROFILER_EVENT_SCOPE(UrbanX_PlazaActor);
        const int32 Index = 20+P.id;
        FVector Floor;
        if (!Support(FVector(P.north,P.east,0),Floor,true)) continue;
        auto& Person = Pedestrians[Index];
        if (!Person) Person = GetWorld()->SpawnActor<AUrbanPedestrian>();
        if (!Person) continue;
        Person->SetActorLocationAndRotation(Floor,FRotator(0,P.yaw,0));
        Record(Floor,true);
        if (City->bWetNightProfile) Person->Pose(P.flags ? 0. : P.distance,Index);
        else Person->Pose(P.distance,Index,P.gaitWeight,&P.attention);
        Walking |= 1u<<Index;
    }
    for (int32 I=0; I<Pedestrians.Num(); ++I)
        if (Pedestrians[I]) Pedestrians[I]->SetActorHiddenInGame((Walking & (1u<<I))==0);
    for (int32 I=0; I<Pool.Num(); ++I)
        if (Pool[I]) Pool[I]->SetActorHiddenInGame((Active & (1u<<I))==0);
}
