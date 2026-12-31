#include "UrbanGameMode.h"
#include "ShotFile.hpp"
#include "City.hpp"
#include "InputActionValue.h"
#include "Components/CapsuleComponent.h"
#include "Components/PrimitiveComponent.h"
#include "Misc/ConfigCacheIni.h"
#include "UrbanCapture.h"
#include "UrbanPedestrian.h"
#include "UrbanTraffic.h"
#include "UrbanWorld.h"
#include "Camera/CameraTypes.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "LevelSequenceActor.h"
#include "LevelSequencePlayer.h"
#include "Exploration.hpp"

namespace {
using UrbanX::View;
bool VisibleSubject(const AActor* Actor)
{
    return IsValid(Actor) && !Actor->IsHidden();
}

template<typename T>
AActor* FindSubject(UWorld* World, const AActor* Previous, const AActor* Skip)
{
    AActor* First = nullptr;
    bool bNext = Previous==nullptr;
    for (TActorIterator<T> It(World); It; ++It)
    {
        if (*It==Skip || !VisibleSubject(*It)) continue;
        if (!First) First=*It;
        if (bNext) return *It;
        if (*It==Previous) bNext=true;
    }
    return First;
}
}

bool AUrbanWalker::SwitchView(uint8 Index)
{
    using UrbanX::View;
    const View From=View(ViewIndex), To=View(Index);
    if (From==To) return true;
    UrbanX::Access Access;
    Access.tracing=Capture->Recording();
    AActor* Subject=nullptr;
    ULevelSequencePlayer* Player=nullptr;
    if (To==View::Sequence)
    {
        for (TActorIterator<ALevelSequenceActor> It(GetWorld()); It; ++It)
            if (It->ActorHasTag(TEXT("UrbanCameraOnly")) && It->GetSequencePlayer())
            {
                Player=It->GetSequencePlayer();
                break;
            }
        Access.sequence=Player && !Player->IsPlaying();
    }
    if (To==View::Traffic)
        Subject=VisibleSubject(VehicleTarget.Get()) ? VehicleTarget.Get() :
            FindSubject<AUrbanVehicle>(GetWorld(),nullptr,nullptr);
    if (To==View::Person)
        Subject=VisibleSubject(PersonTarget.Get()) ? PersonTarget.Get() :
            FindSubject<AUrbanPedestrian>(GetWorld(),nullptr,Avatar.Get());
    Access.target=Subject!=nullptr;
    // The packaged pilot has no live SUMO owner. Never seize a replay vehicle.
    if (!UrbanX::allowed(From,To,Access))
    {
        NoticeUntil=GetWorld()->GetTimeSeconds()+2.5;
        Notice=Access.tracing ? TEXT("Finish the walking trace before changing views") :
            To==View::Drive ? TEXT("Driving requires a live session. Replay is read-only.") :
            To==View::Sequence ? TEXT("No available camera sequence") : TEXT("No available subject");
        UE_LOG(LogUrbanX,Warning,TEXT("View %d unavailable during this session"),Index);
        return false;
    }
    if (To==View::Chase && !IsValid(Avatar))
    {
        Avatar=GetWorld()->SpawnActor<AUrbanPedestrian>(GetActorLocation(),GetActorRotation());
        if (!Avatar) return false;
        Avatar->Tags.Add(TEXT("UrbanWalkerAvatar"));
        Avatar->SetActorEnableCollision(false);
    }
    if (From==View::Sequence)
    {
        if (Sequence.IsValid()) Sequence->Stop();
        Sequence.Reset();
        if (auto* PC=Cast<APlayerController>(GetController())) PC->SetViewTarget(this);
    }
    if (To==View::Traffic) VehicleTarget=Subject;
    if (To==View::Person) PersonTarget=Subject;
    if (IsValid(Avatar)) Avatar->SetActorHiddenInGame(To!=View::Chase);
    if (UrbanX::walking(From) && !UrbanX::walking(To))
    {
        GetCharacterMovement()->StopMovementImmediately();
        Lens=GetActorLocation()+FVector(0,0,64);
        LensRotation=GetControlRotation().GetNormalized();
    }
    if (UrbanX::overhead(To))
    {
        Lens=GetActorLocation()+FVector(0,0,To==View::Satellite ? 13500 : 4500);
        LensRotation=FRotator(-90,0,0);
    }
    Travel=FVector::ZeroVector;
    static const TCHAR* Labels[]={TEXT("First person"),TEXT("Third person"),TEXT("Driver"),
        TEXT("Drone   |   Q / E descend and rise"),TEXT("Sequence   |   1 return"),
        TEXT("Overview   |   Q / E change altitude"),TEXT("Planning   |   Enter sets a reference"),
        TEXT("Traffic   |   Tab next vehicle"),TEXT("People   |   Tab next pedestrian"),
        TEXT("Photo   |   F6 save pose    F7 restore")};
    static_assert(UE_ARRAY_COUNT(Labels)==uint8(View::Count));
    Notice=Labels[Index];
    NoticeUntil=GetWorld()->GetTimeSeconds()+2.;
    ViewIndex=Index;
    if (Player)
    {
        Sequence=Player;
        Player->Play();
    }
    return true;
}

void AUrbanWalker::ValidateSubject()
{
    const View Mode=View(ViewIndex);
    if (UrbanX::follows(Mode) && !VisibleSubject(Mode==View::Person ? PersonTarget.Get() : VehicleTarget.Get()))
        SwitchView(0);
}

void AUrbanWalker::NextTarget()
{
    if (ViewIndex==uint8(View::Traffic))
        VehicleTarget=FindSubject<AUrbanVehicle>(GetWorld(),VehicleTarget.Get(),nullptr);
    if (ViewIndex==uint8(View::Person))
        PersonTarget=FindSubject<AUrbanPedestrian>(GetWorld(),PersonTarget.Get(),Avatar.Get());
}

void AUrbanWalker::CycleView()
{
    for (uint8 Step=1; Step<uint8(View::Count); ++Step)
    {
        const uint8 Candidate=(ViewIndex+Step)%uint8(View::Count);
        if (Candidate!=uint8(View::Sequence) && Candidate!=uint8(View::Drive) && SwitchView(Candidate)) break;
    }
}

void AUrbanWalker::Move(FVector Direction)
{
    const View Mode=View(ViewIndex);
    if (UrbanX::walking(Mode)) AddMovementInput(GetActorRotation().RotateVector(Direction));
    else if (UrbanX::overhead(Mode) || Mode==View::Drone || Mode==View::Photo) Travel+=Direction;
}
void AUrbanWalker::Rise() { if (!UrbanX::walking(View(ViewIndex))) Move(FVector::UpVector); }
void AUrbanWalker::Descend() { if (!UrbanX::walking(View(ViewIndex))) Move(-FVector::UpVector); }

void AUrbanWalker::Aim(float Horizontal,float Vertical)
{
    const View Mode=View(ViewIndex);
    const float Scale=Sensitivity*(bComfort ? .55f : 1.f);
    Horizontal*=Scale;
    Vertical*=Scale*(bInvert ? -1 : 1);
    if (UrbanX::walking(Mode))
    {
        AddControllerYawInput(Horizontal);
        AddControllerPitchInput(-Vertical);
    }
    else if (!UrbanX::overhead(Mode) && Mode!=View::Sequence)
    {
        LensRotation.Yaw=FRotator::NormalizeAxis(LensRotation.Yaw+Horizontal);
        LensRotation.Pitch=FMath::Clamp(LensRotation.Pitch+Vertical,-89.,89.);
    }
}

void AUrbanWalker::Tick(float Seconds)
{
    Super::Tick(Seconds);
    if ((!bHasSafeGround || FVector::DistSquared(LastSafe,GetActorLocation())>2500.) &&
        GetCharacterMovement()->IsMovingOnGround() && CanStand(GetActorLocation()))
    {
        LastSafe=GetActorLocation();
        bHasSafeGround=true;
    }
    const View Mode=View(ViewIndex);
    if (Mode==View::Chase && IsValid(Avatar))
    {
        Stride+=GetVelocity().Size2D()*Seconds;
        Avatar->SetActorLocationAndRotation(GetActorLocation()-FVector(0,0,96),GetActorRotation());
        Avatar->Pose(Stride,0);
    }
    if (Mode==View::Sequence && (!Sequence.IsValid() || !Sequence->IsPlaying())) SwitchView(0);
    ValidateSubject();
    if (Travel.IsNearlyZero()) return;
    const double Speed=UrbanX::overhead(Mode) ? 3000 : Mode==View::Photo ? 125 : 850;
    FVector End=Lens+FRotator(0,LensRotation.Yaw,0).RotateVector(Travel.GetClampedToMaxSize(1))*
        Speed*FMath::Min(Seconds,.1f)*(bComfort ? .5 : 1.);
    Travel=FVector::ZeroVector;
    End.X=FMath::Clamp(End.X,-19100.,19100.);
    End.Y=FMath::Clamp(End.Y,-19100.,19100.);
    End.Z=FMath::Clamp(End.Z,UrbanX::overhead(Mode) ? 3500. : -500.,20000.);
    FHitResult Hit;
    if (!UrbanX::overhead(Mode) && GetWorld()->SweepSingleByChannel(Hit,Lens,End,FQuat::Identity,
        ECC_Camera,FCollisionShape::MakeSphere(12),FCollisionQueryParams(NAME_None,false,this)))
    {
        if (Hit.bStartPenetrating) { SwitchView(0); return; }
        End=Hit.Location+Hit.Normal*2;
    }
    Lens=End;
}

void AUrbanWalker::CalcCamera(float Seconds,FMinimalViewInfo& Out)
{
    Super::CalcCamera(Seconds,Out);
    const View Mode=View(ViewIndex);
    Out.FOV=Mode==View::Photo ? PhotoFov : Fov;
    if (Mode==View::Walk || Mode==View::Sequence) return;
    if (Mode==View::Chase || UrbanX::follows(Mode))
    {
        AActor* Subject=Mode==View::Chase ? this : Mode==View::Person ? PersonTarget.Get() : VehicleTarget.Get();
        if (!VisibleSubject(Subject)) return;
        const FVector Pivot=Subject->GetActorLocation()+FVector(0,0,Mode==View::Chase ? 64 : 155);
        if (Mode!=View::Chase) Out.Rotation=LensRotation;
        const FVector End=Pivot-Out.Rotation.Vector()*(Mode==View::Traffic ? 750 : 300);
        FHitResult Hit;
        FCollisionQueryParams Params(NAME_None,false,this);
        Params.AddIgnoredActor(Subject);
        if (IsValid(Avatar)) Params.AddIgnoredActor(Avatar);
        Out.Location=GetWorld()->SweepSingleByChannel(Hit,Pivot,End,FQuat::Identity,ECC_Camera,
            FCollisionShape::MakeSphere(14),Params) ? Hit.Location : End;
        return;
    }
    Out.Location=Lens;
    Out.Rotation=LensRotation;
}

void AUrbanWalker::StickInput(const FInputActionValue& Value,uint8 Axis)
{
    const float Amount=static_cast<float>(UrbanX::stick(Value.Get<float>()));
    if (Axis==0) Move(FVector::RightVector*Amount);
    if (Axis==1) Move(FVector::ForwardVector*Amount);
    const float Angle=Amount*100.f*GetWorld()->GetDeltaSeconds();
    if (Axis==2) Aim(Angle,0);
    if (Axis==3) Aim(0,Angle);
}

void AUrbanWalker::SavePhoto()
{
    if (ViewIndex!=uint8(View::Photo)) return;
    const auto Data=UrbanX::saveShot({Lens.X,Lens.Y,Lens.Z,LensRotation.Pitch,LensRotation.Yaw,PhotoFov});
    if (Data.empty()) return;
    GConfig->SetString(TEXT("UrbanX.Photo"),TEXT("Pilot"),UTF8_TO_TCHAR(Data.c_str()),GGameUserSettingsIni);
    GConfig->Flush(false,GGameUserSettingsIni);
}

void AUrbanWalker::RestorePhoto()
{
    FString Data;
    UrbanX::Shot Shot{};
    if (!GConfig->GetString(TEXT("UrbanX.Photo"),TEXT("Pilot"),Data,GGameUserSettingsIni)
        || !UrbanX::loadShot(TCHAR_TO_UTF8(*Data),Shot)) return;
    const FVector Position(Shot.north,Shot.east,Shot.up);
    FHitResult Support;
    if (!GetWorld()->LineTraceSingleByChannel(Support,Position,FVector(Position.X,Position.Y,-1200),
        ECC_Visibility,FCollisionQueryParams(NAME_None,false,this))) return;
    if (GetWorld()->OverlapBlockingTestByChannel(Position,FQuat::Identity,ECC_Camera,
        FCollisionShape::MakeSphere(12),FCollisionQueryParams(NAME_None,false,this))) return;
    if (!SwitchView(uint8(View::Photo))) return;
    Lens=Position;
    LensRotation=FRotator(Shot.pitch,Shot.yaw,0);
    PhotoFov=static_cast<float>(Shot.fov);
}

bool AUrbanWalker::CanStand(const FVector& Position) const
{
    if (Position.ContainsNaN() || FMath::Abs(Position.X)>19100 || FMath::Abs(Position.Y)>19100 ||
        Position.Z < -1000 || Position.Z > 3000) return false;
    const FCollisionQueryParams Params(NAME_None,false,this);
    const auto* Capsule=GetCapsuleComponent();
    const float Height=Capsule->GetScaledCapsuleHalfHeight();
    const FCollisionShape Shape=FCollisionShape::MakeCapsule(Capsule->GetScaledCapsuleRadius(),Height);
    FHitResult Floor;
    return !GetWorld()->OverlapBlockingTestByChannel(Position,FQuat::Identity,ECC_Pawn,Shape,Params)
        && GetWorld()->LineTraceSingleByChannel(Floor,Position,Position-FVector(0,0,Height+10),ECC_Pawn,Params)
        && GetCharacterMovement()->IsWalkable(Floor);
}

void AUrbanWalker::Recover()
{
    if (Capture->Recording() || !SwitchView(0)) return;
    // Check both authored ground level and the last supported point against live geometry.
    const FVector Candidates[]={LastSafe,FVector(-350,-250,100)};
    for (int32 I=bHasSafeGround ? 0 : 1; I<UE_ARRAY_COUNT(Candidates); ++I)
    {
        if (!CanStand(Candidates[I])) continue;
        if (TeleportTo(Candidates[I],GetActorRotation(),false,false))
        {
            GetCharacterMovement()->StopMovementImmediately();
            return;
        }
    }
    Notice=TEXT("No clear loaded floor. R reloads the pilot.");
    NoticeUntil=GetWorld()->GetTimeSeconds()+3.;
}

FString AUrbanWalker::ViewNotice() const
{
    return GetWorld()->GetTimeSeconds()<NoticeUntil ? Notice : FString();
}

void AUrbanWalker::PlacePin()
{
    if (ViewIndex!=uint8(View::Planner))
    {
        ShopPrompt(true);
        return;
    }
    Pin=Lens;
    bPinned=true;
}

FString AUrbanWalker::PlanningReadout() const
{
    const FString Measure=bPinned ?
        FString::Printf(TEXT("Plan distance %.2f m"),FVector::Dist2D(Pin,Lens)/100.) :
        FString(TEXT("Enter to measure"));
    return FString::Printf(TEXT("Grid north up   |   EPSG:25831   E %.2f   N %.2f   |   %s"),
        UrbanX::OriginEast+Lens.Y/100.,UrbanX::OriginNorth+Lens.X/100.,*Measure);
}

FString AUrbanWalker::ShopPrompt(bool bUse) const
{
    if (!UrbanX::walking(UrbanX::View(ViewIndex)) || !GetCharacterMovement()->IsMovingOnGround()
        || Capture->Recording()) return {};
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    if (!City || City->bCredits) return {};

    // Use the grounded pawn's bearing and a waist-height ray. A detached
    // camera, a wall or a closed window must never provide a remote pickup.
    const FVector Start = GetActorLocation()-FVector(0,0,20);
    const FVector End = Start+FRotator(0,GetControlRotation().Yaw,0).Vector()*145;
    FHitResult Hit;
    FCollisionQueryParams Query(SCENE_QUERY_STAT(UrbanShop),false,this);
    if (!GetWorld()->LineTraceSingleByChannel(Hit,Start,End,ECC_Visibility,Query)) return {};
    const auto* Component = Hit.GetComponent();
    if (!Component) return {};
    for (const FName Tag : Component->ComponentTags)
        if (Tag==FName(TEXT("cafe_counter")) || Tag==FName(TEXT("books_counter")))
            return City->ShopInteraction(Tag,bUse);
    return {};
}
