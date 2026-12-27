#include "UrbanGameMode.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "UrbanWorld.h"
#include "Engine/Engine.h"
#include "Engine/World.h"
#include "Kismet/GameplayStatics.h"
#include "Misc/AutomationTest.h"

IMPLEMENT_SIMPLE_AUTOMATION_TEST(FUrbanPilotTest,"UrbanX.Pilot.SpawnAndClock",
    EAutomationTestFlags::ClientContext | EAutomationTestFlags::ProductFilter)

bool FUrbanPilotTest::RunTest(const FString& Parameters)
{
    for (const FWorldContext& Context : GEngine->GetWorldContexts())
    {
        UWorld* World = Context.World();
        if (!World || World->WorldType != EWorldType::Game || !World->GetMapName().EndsWith(TEXT("Pilot"))) continue;
        auto* Walker = Cast<AUrbanWalker>(UGameplayStatics::GetPlayerPawn(World,0));
        auto* City = World->GetSubsystem<UUrbanWorld>();
        if (!TestNotNull(TEXT("Walker"),Walker) || !TestNotNull(TEXT("Subsystem"),City)) return false;
        TestTrue(TEXT("Possessed"),Walker->IsLocallyControlled());
        TestTrue(TEXT("Start"),Walker->GetActorLocation().Equals(FVector(-350,-250,96),12));
        TestTrue(TEXT("Offline data"),City->HasCity());
        City->ResetClock();
        City->ToggleFreeze();
        City->Tick(.5f);
        TestTrue(TEXT("Paused"),City->IsFrozen() && City->SimulationTick()==0);
        City->SingleStep();
        TestTrue(TEXT("Step"),City->IsFrozen() && City->SimulationTick()==1);
        City->ResetClock();
        TestTrue(TEXT("Reset"),!City->IsFrozen() && City->SimulationTick()==0);
        return true;
    }
    AddError(TEXT("Start the Pilot map with -game"));
    return false;
}
#endif
