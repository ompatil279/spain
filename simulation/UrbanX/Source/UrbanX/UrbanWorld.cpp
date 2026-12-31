#include "UrbanWorld.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "City.hpp"
#include "SimulationClock.hpp"
#include "Shop.hpp"
#include "QueueClearance.hpp"
#include "UrbanPedestrian.h"
#include "EngineUtils.h"
#include "GameFramework/Character.h"
#include "Components/CapsuleComponent.h"
#include "Kismet/GameplayStatics.h"

DEFINE_LOG_CATEGORY(LogUrbanX);

struct FUrbanState
{
    UrbanX::SimulationClock Clock;
    UrbanX::Shops Shops;
    UrbanX::QueueClearance Queues[2];
    std::vector<UrbanX::Segment> Lines;
};

void UUrbanWorld::Initialize(FSubsystemCollectionBase& Collection)
{
    Super::Initialize(Collection);
    bWetNightProfile = FParse::Param(FCommandLine::Get(),TEXT("UrbanWetNight"));
    if (bWetNightProfile) DesiredWeather=4;
    State = MakeShared<FUrbanState>();
    const FString Path = FPaths::ProjectContentDir() / TEXT("UrbanXData/Eixample.uxcity");
    TArray<uint8> Bytes;
    if (!FFileHelper::LoadFileToArray(Bytes,*Path) || Bytes.IsEmpty() ||
        !UrbanX::loadCity(std::string_view(reinterpret_cast<const char*>(Bytes.GetData()),Bytes.Num()),State->Lines))
    {
        UE_LOG(LogUrbanX,Error,TEXT("Review package missing or invalid. GIS overlay disabled."));
        return;
    }
    UE_LOG(LogUrbanX,Display,TEXT("Offline city ready: %d segments. OSM 11142084213 = UE (0,0,0), local test plane."),
           static_cast<int32>(State->Lines.size()));
}

void UUrbanWorld::Deinitialize()
{
    State.Reset();
    Super::Deinitialize();
}

TStatId UUrbanWorld::GetStatId() const
{
    RETURN_QUICK_DECLARE_CYCLE_STAT(UUrbanWorld, STATGROUP_Tickables);
}

void UUrbanWorld::Tick(float DeltaTime)
{
    if (State && !State->Clock.update(DeltaTime)) UE_LOG(LogUrbanX,Error,TEXT("Invalid clock delta"));
}

bool UUrbanWorld::HasCity() const { return State && !State->Lines.empty(); }
int64 UUrbanWorld::SimulationTick() const { return State ? State->Clock.tick() : 0; }
bool UUrbanWorld::IsFrozen() const { return State && State->Clock.paused(); }

void UUrbanWorld::ToggleFreeze()
{
    if (!State) return;
    State->Clock.toggle();
    UE_LOG(LogUrbanX,Display,TEXT("Frozen=%d tick=%lld"),State->Clock.paused(),SimulationTick());
}

void UUrbanWorld::SingleStep()
{
    if (!IsFrozen()) return;
    if (State->Clock.step())
    {
        UE_LOG(LogUrbanX,Display,TEXT("Step tick=%lld"),SimulationTick());
    }
}

void UUrbanWorld::ResetClock()
{
    if (!State) return;
    State->Clock.reset();
    State->Shops = UrbanX::Shops{};
    for (auto& Queue : State->Queues) Queue.seek(0);
}

void UUrbanWorld::AddLines(UInstancedStaticMeshComponent& Mesh,int32 East,int32 North,bool Buildings) const
{
    if (!HasCity()) return;
    TArray<FTransform> Poses;
    for (const auto& S : State->Lines)
    {
        if (S.eastCell!=East || S.northCell!=North || (S.layer=='B')!=Buildings) continue;
        const FVector A(S.n0,S.e0,Buildings ? 1.5 : 0.6);
        const FVector B(S.n1,S.e1,A.Z);
        Poses.Emplace((B-A).Rotation(),(A+B)*0.5,FVector((B-A).Size()/100.0,Buildings ? .12 : .24,.006));
    }
    if (!Poses.IsEmpty()) Mesh.AddInstances(Poses,false,true,false);
}

double UUrbanWorld::SimulationBlend() const { return State ? State->Clock.blend() : 0; }
double UUrbanWorld::Speed() const { return State ? State->Clock.speed() : 1; }
void UUrbanWorld::ChangeSpeed(double Factor)
{
    if (State) State->Clock.setSpeed(FMath::Clamp(Speed()*Factor,.25,4.));
}
void UUrbanWorld::SkipSeconds(int32 Delta)
{
    if (State && State->Clock.seek(FMath::Max<int64>(0,SimulationTick()+int64(Delta)*20)))
    {
        State->Shops.rewind(SimulationTick());
        for (auto& Queue : State->Queues) Queue.seek(SimulationTick());
    }
}

FString UUrbanWorld::ShopInteraction(FName CounterTag, bool bUse)
{
    using UrbanX::Counter;
    using UrbanX::Service;
    if (!HasCity() || ShopMinute<0) return {};
    const bool bCafe = CounterTag==FName(TEXT("cafe_counter"));
    if (!bCafe && CounterTag!=FName(TEXT("books_counter"))) return {};
    const Counter Shop = bCafe ? Counter::Cafe : Counter::Books;
    const int64 TickIndex = SimulationTick();
    if (bUse) State->Shops.use(Shop,TickIndex,ShopMinute,IsFrozen());
    const auto Phase = State->Shops.status(Shop,TickIndex,ShopMinute);
    if (Phase==Service::Closed)
        return bCafe ? TEXT("Cafè del Xamfrà   /   Tancat   07–20 h") : TEXT("Llibres de Barri   /   Tancat   09–20 h");
    if (Phase==Service::Collected)
        return bCafe ? TEXT("Cafè recollit. Bon profit!") : TEXT("Llibre recollit. Bona lectura!");
    if (IsFrozen()) return TEXT("P   /   Reprèn la simulació");
    if (Phase==Service::Preparing)
        return bCafe ? TEXT("Preparant el cafè…") : TEXT("Preparant el llibre…");
    if (Phase==Service::Ready)
        return bCafe ? TEXT("Enter / A   Recull el cafè") : TEXT("Enter / A   Recull el llibre");
    return bCafe ? TEXT("Enter / A   Demana un cafè") : TEXT("Enter / A   Reserva un llibre");
}

UrbanX::Service UUrbanWorld::StaffService(FName CounterTag) const
{
    using UrbanX::Counter;
    using UrbanX::Service;
    if (!HasCity()) return Service::Closed;
    const bool bCafe=CounterTag==FName(TEXT("cafe_counter"));
    if (!bCafe && CounterTag!=FName(TEXT("books_counter"))) return Service::Closed;
    if (ShopMinute<(bCafe ? 420 : 540) || ShopMinute>=1200) return Service::Closed;
    return State->Shops.status(bCafe ? Counter::Cafe : Counter::Books,SimulationTick(),ShopMinute);
}

UrbanX::QueueFrame UUrbanWorld::SampleQueue(FName CounterTag,const FTransform& Frame) const
{
    using UrbanX::Counter;
    const bool bCafe=CounterTag==FName(TEXT("cafe_counter"));
    const auto Kind=bCafe ? Counter::Cafe : Counter::Books;
    if (!HasCity() || (!bCafe && CounterTag!=FName(TEXT("books_counter"))))
        return UrbanX::shopQueue(Kind,0,0,-1);

    // Sample the player's physical pawn, independently of the active lens.
    std::vector<UrbanX::Bystander> Nearby;
    auto Observe=[&](const FVector& Foot)
    {
        const FVector Local=Frame.InverseTransformPositionNoScale(Foot);
        if (FMath::Abs(Local.Z)<90 && Local.X>=-190 && Local.X<=100 &&
            Local.Y>=35 && Local.Y<=520)
            Nearby.push_back({Local.X,Local.Y});
    };
    if (const auto* Pawn=UGameplayStatics::GetPlayerCharacter(GetWorld(),0))
        Observe(Pawn->GetActorLocation()-FVector(0,0,Pawn->GetCapsuleComponent()->GetScaledCapsuleHalfHeight()));
    for (TActorIterator<AUrbanPedestrian> It(GetWorld()); It; ++It)
    {
        if (It->IsHidden() || It->ActorHasTag(TEXT("UrbanShopCustomer")) ||
            It->ActorHasTag(TEXT("UrbanShopStaff")) || It->ActorHasTag(TEXT("UrbanWalkerAvatar"))) continue;
        Observe(It->GetActorLocation());
    }
    return State->Queues[bCafe ? 0 : 1].sample(Kind,SimulationTick(),SimulationBlend(),ShopMinute,Nearby);
}
