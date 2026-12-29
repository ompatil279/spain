#include "UrbanWorld.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "City.hpp"
#include "SimulationClock.hpp"

DEFINE_LOG_CATEGORY(LogUrbanX);

struct FUrbanState
{
    UrbanX::SimulationClock Clock;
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
    if (State) State->Clock.seek(FMath::Max<int64>(0,SimulationTick()+int64(Delta)*20));
}
