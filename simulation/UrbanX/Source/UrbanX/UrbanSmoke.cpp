#include "UrbanGameMode.h"
#if WITH_DEV_AUTOMATION_TESTS
#include "UrbanWorld.h"
#include "ShopQueue.hpp"
#include "UrbanGreyTile.h"
#include "EngineUtils.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/StaticMeshComponent.h"
#include "UrbanPedestrian.h"
#include "WalkerAttention.hpp"
#include "Components/PoseableMeshComponent.h"
#include "Misc/PackageName.h"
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
        // Verify the neutral fallback without a floor inside the short traces.
        Subject->SetActorLocation(Anchor+FVector(0,0,18000));
        Subject->TriedVariant=0; // Exercise the missing-package fallback first.
        Subject->Pose(30.,0,1.);
        TInlineComponentArray<UStaticMeshComponent*> BodyParts;
        Subject->GetComponents(BodyParts);
        int32 Shoes=0;
        for (auto* Part : BodyParts)
        {
            const bool bLeft=Part->GetFName()==FName(TEXT("Part5"));
            if (!bLeft && Part->GetFName()!=FName(TEXT("Part10"))) continue;
            ++Shoes;
            TestTrue(TEXT("Walking shoe height"),FMath::IsNearlyEqual(
                Part->GetRelativeLocation().Z,bLeft ? 5. : 13.,.01));
        }
        TestEqual(TEXT("Two walking shoes"),Shoes,2);
        Subject->Pose(30.,0,0.);
        for (auto* Part : BodyParts)
            if (Part->GetFName()==FName(TEXT("Part5")) || Part->GetFName()==FName(TEXT("Part10")))
                TestTrue(TEXT("Both feet settle"),FMath::IsNearlyEqual(Part->GetRelativeLocation().Z,5.,.01));
        Subject->TriedVariant=-1;
        for (int32 Variant=0;Variant<3;++Variant)
        {
            const FString Asset=FString::Printf(TEXT("/Game/UrbanX/Walkers/V%d/SK_Walker%d"),Variant,Variant);
            if (!FPackageName::DoesPackageExist(Asset)) continue;
            Subject->Pose(30.,Variant,1.);
            TestTrue(TEXT("Walker binding validated"),Subject->Binding.IsValid());
            if (!TestNotNull(TEXT("Walker component"),Subject->Skin.Get())) return false;
            TestTrue(TEXT("Walker skin visible"),Subject->Skin->IsVisible());
            TestFalse(TEXT("Proxy hidden"),Subject->Parts[0]->IsVisible());
            TestFalse(TEXT("Skin collision disabled"),Subject->Skin->IsCollisionEnabled());
            if (Subject->Skin->GetBoneIndex(FName(TEXT("brow_l")))!=INDEX_NONE)
            {
                auto HeadLocal=[&](const FName Bone)
                {
                    const auto Head=Subject->Skin->GetBoneTransformByName(FName(TEXT("head")),EBoneSpaces::ComponentSpace);
                    const auto Part=Subject->Skin->GetBoneTransformByName(Bone,EBoneSpaces::ComponentSpace);
                    return Head.GetRotation().UnrotateVector(Part.GetTranslation()-Head.GetTranslation());
                };
                const FName Lip(TEXT("lip_r")),Brow(TEXT("brow_l"));
                const auto RestLip=HeadLocal(Lip),RestBrow=HeadLocal(Brow);
                const UrbanX::WalkerAttention Friendly{.45,1,1,0},Alert{-.45,1,0,1};
                Subject->Pose(30.,Variant,1.,&Friendly);
                TestTrue(TEXT("Smile moves corner"),(HeadLocal(Lip)-RestLip).Size()>.7);
                TestTrue(TEXT("Head turn preserves brow"),HeadLocal(Brow).Equals(RestBrow,.02));
                Subject->Pose(30.,Variant,1.,&Alert);
                TestTrue(TEXT("Proximity raises brow"),(HeadLocal(Brow)-RestBrow).Size()>.75);
            }
            Subject->Pose(30.,Variant);
            TestFalse(TEXT("Legacy pose hides walker skin"),Subject->Skin->IsVisible());
            TestTrue(TEXT("Proxy restored"),Subject->Parts[0]->IsVisible());
        }
        Subject->SetActorLocation(Anchor);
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
        TestTrue(TEXT("No remote order at spawn"),Walker->ShopPrompt(true).IsEmpty());
        if (!TActorIterator<AUrbanGreyTile>(World)) return true; // Legacy line-only map.
        TSet<FName> Found;
        const int32 SavedMinute=City->ShopMinute;
        City->ShopMinute=600;
        for (TActorIterator<AUrbanGreyTile> It(World); It; ++It)
        {
            TInlineComponentArray<UInstancedStaticMeshComponent*> Meshes;
            It->GetComponents(Meshes);
            for (auto* Mesh : Meshes)
            {
                for (const FName Tag : Mesh->ComponentTags)
                {
                    if (Tag!=FName(TEXT("cafe_counter")) && Tag!=FName(TEXT("books_counter"))) continue;
                    TestFalse(TEXT("Unique service counter"),Found.Contains(Tag));
                    Found.Add(Tag);
                    FTransform Pose;
                    if (!TestTrue(TEXT("Counter transform"),Mesh->GetInstanceTransform(0,Pose,true))) continue;
                    const FVector Target=Pose.GetLocation()+FVector(0,0,27);
                    const FVector Front=Target+Pose.GetUnitAxis(EAxis::Y)*120;
                    FHitResult Hit;
                    World->LineTraceSingleByChannel(Hit,Front,Target,ECC_Visibility);
                    TestTrue(TEXT("Unobstructed counter"),Hit.GetComponent()==Mesh);
                    TestTrue(TEXT("Order placed"),City->ShopInteraction(Tag,true).Contains(TEXT("Preparant")));
                }
            }
        }
        TestEqual(TEXT("Two shops loaded"),Found.Num(),2);
        int32 StaffCount=0;
        for (TActorIterator<AUrbanPedestrian> It(World);It;++It)
            if (It->ActorHasTag(TEXT("UrbanShopStaff")))
            {
                ++StaffCount;
                TestFalse(TEXT("Staff proxy does not block the walker"),It->GetActorEnableCollision());
                TestTrue(TEXT("Staff owned by its streamed tile"),It->GetOwner() && It->GetOwner()->IsA<AUrbanGreyTile>());
            }
        TestEqual(TEXT("One employee per shop"),StaffCount,2);
        auto CheckPickups=[&](bool bExpected)
        {
            int32 Count=0;
            for (TActorIterator<AUrbanGreyTile> It(World);It;++It)
            {
                It->RefreshPickups(*City);
                for (const auto& Pair : It->Pickups)
                {
                    ++Count;
                    TestEqual(TEXT("Pickup visibility"),Pair.Value->IsVisible(),bExpected);
                    TestEqual(TEXT("Pickup components"),Pair.Value->GetNumChildrenComponents(),6);
                    for (const auto& Child : Pair.Value->GetAttachChildren())
                    {
                        auto* Piece=Cast<UPrimitiveComponent>(Child);
                        TestTrue(TEXT("Pickup cannot block selection"),Piece &&
                            Piece->GetCollisionEnabled()==ECollisionEnabled::NoCollision);
                        TestEqual(TEXT("Part visibility"),Child->IsVisible(),bExpected);
                    }
                }
            }
            TestEqual(TEXT("One pickup per shop"),Count,2);
        };
        CheckPickups(false);
        City->SkipSeconds(7);
        CheckPickups(true);
        for (const FName Tag : Found)
        {
            TestTrue(TEXT("Pickup offered"),City->ShopInteraction(Tag,false).Contains(TEXT("Recull")));
            TestTrue(TEXT("Pickup confirmed"),City->ShopInteraction(Tag,true).Contains(TEXT("recollit")));
        }
        CheckPickups(false);
        City->SkipSeconds(-1);
        CheckPickups(true);
        int32 CustomerCount=0;
        for (TActorIterator<AUrbanGreyTile> It(World);It;++It)
        {
            City->ShopMinute=1200;
            It->RefreshCustomers(*City);
            for (const auto& Customer : It->Customers)
            {
                ++CustomerCount;
                if (!TestNotNull(TEXT("Customer spawned"),Customer.Get())) continue;
                TestTrue(TEXT("Closed shop hides customers"),Customer->IsHidden());
                TestFalse(TEXT("Queue never blocks the player"),Customer->GetActorEnableCollision());
                TestTrue(TEXT("Tile owns customer"),Customer->GetOwner()==*It);
            }
            City->ShopMinute=600;
            It->RefreshCustomers(*City);
        }
        TestEqual(TEXT("Two customers per counter"),CustomerCount,4);
        // Isolate the sample from the live crowd using an unoccupied test frame.
        City->ResetClock();
        const FTransform ProbeFrame(FQuat::Identity,FVector(0,0,12000));
        auto* Blocker=World->SpawnActor<AUrbanPedestrian>(
            ProbeFrame.TransformPosition(FVector(-108,315,0)),FRotator::ZeroRotator);
        if (!TestNotNull(TEXT("Clearance fixture"),Blocker)) return false;
        const FName CafeTag(TEXT("cafe_counter"));
        City->Tick(1.f);
        const auto Stopped=City->SampleQueue(CafeTag,ProbeFrame);
        TestTrue(TEXT("Doorway yield"),Stopped.people[0].y>=390 && Stopped.people[0].y<396);
        Blocker->SetActorHiddenInGame(true);
        City->Tick(.25f);
        const auto Clear=City->SampleQueue(CafeTag,ProbeFrame);
        TestTrue(TEXT("Resume after clearance"),Clear.people[0].y<Stopped.people[0].y);
        City->ResetClock();
        Blocker->SetActorLocation(ProbeFrame.TransformPosition(FVector(-55,162,0)));
        Blocker->SetActorHiddenInGame(false);
        UrbanX::QueueFrame Bypass;
        for (int Step=0;Step<12;++Step)
        {
            City->Tick(.25f);
            Bypass=City->SampleQueue(CafeTag,ProbeFrame);
        }
        TestTrue(TEXT("Take the inside detour"),Bypass.people[0].y>230 && Bypass.people[0].x>-108);
        Blocker->Destroy();
        City->ShopMinute=SavedMinute;
        City->ResetClock();
        return true;
    }
    AddError(TEXT("Start the Pilot map with -game"));
    return false;
}
#endif
