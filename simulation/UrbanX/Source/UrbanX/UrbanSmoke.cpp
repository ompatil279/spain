#include "UrbanGameMode.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "UrbanWorld.h"
#include "UrbanPedestrian.h"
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
        const FVector Anchor=Walker->GetActorLocation();
        TestFalse(TEXT("No diagnostics at spawn"),Walker->bDiagnostics);
        TestFalse(TEXT("Replay has no driver"),Walker->SwitchView(2));
        TestFalse(TEXT("Unknown view"),Walker->SwitchView(200));
        for (uint8 I : {1,3,5,6,9,0})
        {
            TestTrue(TEXT("Switch accepted"),Walker->SwitchView(I));
            TestTrue(TEXT("Mode updated"),Walker->CurrentView()==I);
            if (I==6)
            {
                Walker->PlacePin();
                TestTrue(TEXT("Pin at centre"),Walker->PlanningReadout().Contains(TEXT("0.00 m")));
            }
            TestTrue(TEXT("Pawn unchanged"),Anchor.Equals(Walker->GetActorLocation(),.01));
            TestTrue(TEXT("Clock unchanged"),City->IsFrozen() && City->SimulationTick()==1);
        }
        TestFalse(TEXT("Out of pilot spawn rejected"),Walker->CanStand(FVector(50000,0,96)));
        TestFalse(TEXT("Airborne spawn rejected"),Walker->CanStand(Anchor+FVector(0,0,18000)));
        auto* Subject=World->SpawnActor<AUrbanPedestrian>(Anchor,FRotator::ZeroRotator);
        if (!TestNotNull(TEXT("Observer fixture"),Subject)) return false;
        Walker->PersonTarget=Subject;
        TestTrue(TEXT("Follow pedestrian"),Walker->SwitchView(8));
        Walker->SwitchView(3);
        Walker->SwitchView(8);
        TestTrue(TEXT("Selection retained"),Walker->PersonTarget.Get()==Subject);
        Subject->SetActorHiddenInGame(true);
        Walker->ValidateSubject();
        TestEqual(TEXT("Hidden target releases observer"),int32(Walker->CurrentView()),0);
        Subject->Destroy();
        TestFalse(TEXT("Destroyed target invalidated"),Walker->PersonTarget.IsValid());
        City->ResetClock();
        TestTrue(TEXT("Reset"),!City->IsFrozen() && City->SimulationTick()==0);
        return true;
    }
    AddError(TEXT("Start the Pilot map with -game"));
    return false;
}
#endif
