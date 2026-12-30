#include "UrbanGameMode.h"
#include "UrbanWorld.h"
#include "UrbanCapture.h"
#include "Misc/CommandLine.h"
#include "Misc/Parse.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/GameUserSettings.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "City.hpp"
#include "Misc/ConfigCacheIni.h"
#include "UrbanPedestrian.h"
#include "LevelSequencePlayer.h"
#include "Exploration.hpp"

AUrbanGameMode::AUrbanGameMode()
{
    DefaultPawnClass = AUrbanWalker::StaticClass();
    HUDClass = AUrbanHUD::StaticClass();
}

AUrbanWalker::AUrbanWalker()
{
    GetCapsuleComponent()->InitCapsuleSize(34,96);
    Capture = CreateDefaultSubobject<UUrbanCapture>(TEXT("Capture"));
    GetCharacterMovement()->MaxWalkSpeed = 150;
    bUseControllerRotationYaw = true;
    auto* Eyes = CreateDefaultSubobject<UCameraComponent>(TEXT("Eyes"));
    Eyes->SetupAttachment(GetCapsuleComponent());
    Eyes->SetRelativeLocation(FVector(0,0,64));
    Eyes->bUsePawnControlRotation = true;
}

void AUrbanWalker::RemoveMapping()
{
    if (Mapping && InputSystem.IsValid()) InputSystem->RemoveMappingContext(Mapping);
    Mapping = nullptr;
    InputSystem.Reset();
}

void AUrbanWalker::EndPlay(const EEndPlayReason::Type Reason)
{
    if (Sequence.IsValid()) Sequence->Stop();
    if (IsValid(Avatar)) Avatar->Destroy();
    RemoveMapping();
    Super::EndPlay(Reason);
}

void AUrbanWalker::SetupPlayerInputComponent(UInputComponent* Input)
{
    Super::SetupPlayerInputComponent(Input);
    RemoveMapping();
    auto* PC = Cast<APlayerController>(GetController());
    auto* Enhanced = Cast<UEnhancedInputComponent>(Input);
    InputSystem = PC ? ULocalPlayer::GetSubsystem<UEnhancedInputLocalPlayerSubsystem>(PC->GetLocalPlayer()) : nullptr;
    if (!Enhanced || !InputSystem.IsValid())
    {
        UE_LOG(LogUrbanX,Error,TEXT("Local Enhanced Input unavailable"));
        return;
    }
    Mapping = NewObject<UInputMappingContext>(this);
    auto Action = [this](FKey Key, EInputActionValueType Type = EInputActionValueType::Boolean)
    {
        auto* Item = NewObject<UInputAction>(Mapping);
        Item->ValueType = Type;
        Mapping->MapKey(Item,Key);
        return Item;
    };
    const TCHAR* Section=TEXT("UrbanX.Controls");
    auto Setting=[Section](const TCHAR* Name,float Default,float Low,float High)
    {
        float Value=Default;
        GConfig->GetFloat(Section,Name,Value,GGameUserSettingsIni);
        return FMath::IsFinite(Value) ? FMath::Clamp(Value,Low,High) : Default;
    };
    Sensitivity=Setting(TEXT("Sensitivity"),1,.1f,4);
    Fov=Setting(TEXT("FOV"),90,35,110);
    PhotoFov=Fov;
    GConfig->GetBool(Section,TEXT("InvertY"),bInvert,GGameUserSettingsIni);
    GConfig->GetBool(Section,TEXT("Comfort"),bComfort,GGameUserSettingsIni);
    const TCHAR* Names[]={TEXT("Forward"),TEXT("Back"),TEXT("Left"),TEXT("Right"),TEXT("Rise"),TEXT("Descend")};
    const TArray<FKey> Defaults={EKeys::W,EKeys::S,EKeys::A,EKeys::D,EKeys::E,EKeys::Q};
    TArray<FKey> Keys;
    for (int32 I=0; I<Defaults.Num(); ++I)
    {
        FString Name;
        FKey Key=Defaults[I];
        if (GConfig->GetString(Section,Names[I],Name,GGameUserSettingsIni)) Key=FKey(FName(*Name));
        const FString Label=Key.GetFName().ToString().ToUpper();
        if (Keys.Contains(Key) || Label.Len()!=1 || !FString(TEXT("ABDEFIJNOQSUWXYZ")).Contains(Label))
        {
            UE_LOG(LogUrbanX,Warning,TEXT("Conflicting or reserved movement key, using defaults"));
            Keys=Defaults;
            break;
        }
        Keys.Add(Key);
    }
    Enhanced->BindAction(Action(Keys[0]),ETriggerEvent::Triggered,this,&AUrbanWalker::Forward);
    Enhanced->BindAction(Action(Keys[1]),ETriggerEvent::Triggered,this,&AUrbanWalker::Back);
    Enhanced->BindAction(Action(Keys[2]),ETriggerEvent::Triggered,this,&AUrbanWalker::Left);
    Enhanced->BindAction(Action(Keys[3]),ETriggerEvent::Triggered,this,&AUrbanWalker::Right);
    Enhanced->BindAction(Action(Keys[4]),ETriggerEvent::Triggered,this,&AUrbanWalker::Rise);
    Enhanced->BindAction(Action(Keys[5]),ETriggerEvent::Triggered,this,&AUrbanWalker::Descend);
    const FKey Axes[]={EKeys::Gamepad_LeftX,EKeys::Gamepad_LeftY,EKeys::Gamepad_RightX,EKeys::Gamepad_RightY};
    for (uint8 I=0; I<UE_ARRAY_COUNT(Axes); ++I)
        Enhanced->BindAction(Action(Axes[I],EInputActionValueType::Axis1D),ETriggerEvent::Triggered,this,&AUrbanWalker::StickInput,I);
    Enhanced->BindAction(Action(EKeys::Gamepad_RightShoulder),ETriggerEvent::Triggered,this,&AUrbanWalker::Rise);
    Enhanced->BindAction(Action(EKeys::Gamepad_LeftShoulder),ETriggerEvent::Triggered,this,&AUrbanWalker::Descend);
    Enhanced->BindAction(Action(EKeys::Gamepad_FaceButton_Right),ETriggerEvent::Started,this,&AUrbanWalker::SwitchKey,uint8(0));
    Enhanced->BindAction(Action(EKeys::Gamepad_FaceButton_Top),ETriggerEvent::Started,this,&AUrbanWalker::CycleView);
    Enhanced->BindAction(Action(EKeys::Gamepad_FaceButton_Left),ETriggerEvent::Started,this,&AUrbanWalker::NextTarget);
    Enhanced->BindAction(Action(EKeys::F6),ETriggerEvent::Started,this,&AUrbanWalker::SavePhoto);
    Enhanced->BindAction(Action(EKeys::F7),ETriggerEvent::Started,this,&AUrbanWalker::RestorePhoto);
    Enhanced->BindAction(Action(EKeys::Home),ETriggerEvent::Started,this,&AUrbanWalker::Recover);
    Enhanced->BindAction(Action(EKeys::MouseX,EInputActionValueType::Axis1D),ETriggerEvent::Triggered,this,&AUrbanWalker::Turn);
    Enhanced->BindAction(Action(EKeys::MouseY,EInputActionValueType::Axis1D),ETriggerEvent::Triggered,this,&AUrbanWalker::Look);
    Enhanced->BindAction(Action(EKeys::P),ETriggerEvent::Started,this,&AUrbanWalker::Freeze);
    Enhanced->BindAction(Action(EKeys::Period),ETriggerEvent::Started,this,&AUrbanWalker::Step);
    Enhanced->BindAction(Action(EKeys::R),ETriggerEvent::Started,this,&AUrbanWalker::Restart);
    Enhanced->BindAction(Action(EKeys::H),ETriggerEvent::Started,this,&AUrbanWalker::ToggleDisplay);
    Enhanced->BindAction(Action(EKeys::Left),ETriggerEvent::Started,this,&AUrbanWalker::Earlier);
    Enhanced->BindAction(Action(EKeys::Right),ETriggerEvent::Started,this,&AUrbanWalker::Later);
    Enhanced->BindAction(Action(EKeys::Up),ETriggerEvent::Started,this,&AUrbanWalker::Faster);
    Enhanced->BindAction(Action(EKeys::Down),ETriggerEvent::Started,this,&AUrbanWalker::Slower);
    Enhanced->BindAction(Action(EKeys::T),ETriggerEvent::Started,this,&AUrbanWalker::CycleHour);
    Enhanced->BindAction(Action(EKeys::V),ETriggerEvent::Started,this,&AUrbanWalker::CycleWeather);
    Enhanced->BindAction(Action(EKeys::K),ETriggerEvent::Started,this,&AUrbanWalker::Take);
    Enhanced->BindAction(Action(EKeys::L),ETriggerEvent::Started,this,&AUrbanWalker::Profile);
    Enhanced->BindAction(Action(EKeys::C),ETriggerEvent::Started,this,&AUrbanWalker::Credits);
    Enhanced->BindAction(Action(EKeys::G),ETriggerEvent::Started,this,&AUrbanWalker::Graphics);
    Enhanced->BindAction(Action(EKeys::M),ETriggerEvent::Started,this,&AUrbanWalker::Mute);
    const FKey Modes[] = {EKeys::One,EKeys::Two,EKeys::Three,EKeys::Four,EKeys::Five,
        EKeys::Six,EKeys::Seven,EKeys::Eight,EKeys::Nine,EKeys::Zero};
    for (uint8 I=0; I<UE_ARRAY_COUNT(Modes); ++I)
        Enhanced->BindAction(Action(Modes[I]),ETriggerEvent::Started,this,&AUrbanWalker::SwitchKey,I);
    Enhanced->BindAction(Action(EKeys::Tab),ETriggerEvent::Started,this,&AUrbanWalker::NextTarget);
    Enhanced->BindAction(Action(EKeys::Enter),ETriggerEvent::Started,this,&AUrbanWalker::PlacePin);
    Enhanced->BindAction(Action(EKeys::Gamepad_FaceButton_Bottom),ETriggerEvent::Started,this,&AUrbanWalker::PlacePin);
    InputSystem->AddMappingContext(Mapping,0);
    UE_LOG(LogUrbanX,Display,TEXT("Walker ready at %s"),*GetActorLocation().ToString());
}

void AUrbanWalker::Forward() { Move(FVector::ForwardVector); }
void AUrbanWalker::Back() { Move(-FVector::ForwardVector); }
void AUrbanWalker::Left() { Move(-FVector::RightVector); }
void AUrbanWalker::Right() { Move(FVector::RightVector); }
void AUrbanWalker::Turn(const FInputActionValue& Value) { Aim(Value.Get<float>(),0); }
void AUrbanWalker::Look(const FInputActionValue& Value) { Aim(0,Value.Get<float>()); }
void AUrbanWalker::Freeze() { GetWorld()->GetSubsystem<UUrbanWorld>()->ToggleFreeze(); }
void AUrbanWalker::Step() { GetWorld()->GetSubsystem<UUrbanWorld>()->SingleStep(); }

void AUrbanWalker::Restart()
{
    UGameplayStatics::OpenLevel(this,FName(*UGameplayStatics::GetCurrentLevelName(this,true)));
}

void AUrbanWalker::ToggleDisplay()
{
    bDiagnostics = !bDiagnostics;
}

void AUrbanHUD::DrawHUD()
{
    Super::DrawHUD();
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    auto* Pawn = GetOwningPawn();
    if (!City || !Pawn || !Canvas) return;
    if (City->bCredits)
    {
        DrawRect(FLinearColor(0,0,0,.92f),16,16,640,190);
        DrawText(TEXT("URBANX  /  EIXAMPLE    0.1 DEV      C  close"),FLinearColor::Yellow,32,32);
        DrawText(TEXT("Map data (c) OpenStreetMap contributors   |   ODbL 1.0"),FLinearColor::White,32,62);
        DrawText(TEXT("https://www.openstreetmap.org/copyright"),FLinearColor::White,32,82);
        DrawText(TEXT("ICGC Territorial LiDAR v3.1   |   edited terrain and roofs"),FLinearColor::White,32,106);
        DrawText(TEXT("https://creativecommons.org/licenses/by/4.0/"),FLinearColor::White,32,126);
        DrawText(TEXT("SUMO traffic, schedules, architecture and sound are experimental."),FLinearColor::White,32,150);
        DrawText(TEXT("Source and changes    github.com/ompatil279/spain"),FLinearColor::White,32,172);
        return;
    }
    const auto* Walker = Cast<AUrbanWalker>(Pawn);
    if (!Walker) return;
    const FString Shop=Walker->ShopPrompt(false);
    if (!Shop.IsEmpty())
    {
        int32 Width=0, Height=0;
        if (auto* PC=GetOwningPlayerController()) PC->GetViewportSize(Width,Height);
        const float Left=FMath::Max(0.f,Width*.5f-200.f);
        DrawRect(FLinearColor(.025f,.065f,.07f,.94f),Left,Height-88,400,42);
        DrawText(Shop,FLinearColor::White,Left+16,Height-75);
    }
    const FString Message=Walker->ViewNotice();
    if (!Message.IsEmpty())
    {
        DrawRect(FLinearColor(0,0,0,.8f),16,220,500,35);
        DrawText(Message,FLinearColor::White,28,230);
    }
    if (Walker->CurrentView()==uint8(UrbanX::View::Planner))
    {
        int32 W=0,Height=0;
        if (auto* PC=GetOwningPlayerController()) PC->GetViewportSize(W,Height);
        DrawRect(FLinearColor::Yellow,W*.5f-7,Height*.5f-1,14,2);
        DrawRect(FLinearColor::Yellow,W*.5f-1,Height*.5f-7,2,14);
        DrawRect(FLinearColor(0,0,0,.82f),16,265,640,38);
        DrawText(Walker->PlanningReadout(),FLinearColor::White,28,275);
    }
    if (!Walker->bDiagnostics) return;
    const FVector P = Pawn->GetActorLocation();
    DrawRect(FLinearColor(0,0,0,.78f),16,16,630,192);
    DrawText(FString::Printf(TEXT("URBANX  |  %s  |  tick %lld  %s"),
        City->HasCity()?TEXT("EIXAMPLE REVIEW"):TEXT("INVALID GIS"),City->SimulationTick(),
        City->IsFrozen()?TEXT("PAUSED"):TEXT("20 Hz")),FLinearColor::Yellow,28,22);
    DrawText(FString::Printf(TEXT("EPSG:25831   E %.3f   N %.3f   |   X %.0f   Y %.0f cm"),
        UrbanX::OriginEast+P.Y/100,UrbanX::OriginNorth+P.X/100,P.X,P.Y),FLinearColor::White,28,42);
    DrawText(TEXT("Girona / Consell de Cent   |   node 11142084213 = (0,0)   |   +X north"),FLinearColor::White,28,62);
    DrawText(TEXT("WASD move   Mouse look   P pause   . step   R restart   H HUD"),FLinearColor::White,28,82);
    DrawText(FString::Printf(TEXT("Speed %.2fx   |   Arrows up/down speed, left/right seek 5 s"),City->Speed()),FLinearColor::White,28,122);
    DrawText(City->SignalState,FLinearColor::Yellow,28,142);
    const auto* Config = UGameUserSettings::GetGameUserSettings();
    DrawText(FString::Printf(TEXT("C credits   G quality %d   M audio %s    K take 60 s    L profile 90 s"),
        Config ? Config->GetOverallScalabilityLevel() : -1, City->bMuted ? TEXT("off") : TEXT("on")),
        FLinearColor::White,28,184);
    DrawText(City->WeatherState,FLinearColor::White,28,162);
    DrawText(TEXT("(c) OpenStreetMap contributors ODbL   |   ICGC LiDAR modified CC BY 4.0"),FLinearColor::White,28,102);
}

void AUrbanWalker::Earlier() { GetWorld()->GetSubsystem<UUrbanWorld>()->SkipSeconds(-5); }
void AUrbanWalker::Later() { GetWorld()->GetSubsystem<UUrbanWorld>()->SkipSeconds(5); }
void AUrbanWalker::Faster() { GetWorld()->GetSubsystem<UUrbanWorld>()->ChangeSpeed(2); }
void AUrbanWalker::Slower() { GetWorld()->GetSubsystem<UUrbanWorld>()->ChangeSpeed(.5); }

void AUrbanWalker::CycleHour()
{
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    City->ViewTime = (City->ViewTime+1)%3;
}
void AUrbanWalker::CycleWeather()
{
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    City->DesiredWeather = (City->DesiredWeather+1)%5;
}

void AUrbanWalker::Take() { if (ViewIndex==0) Capture->Start(60); }
void AUrbanWalker::Profile()
{
    if (ViewIndex==0)
        Capture->Start(FParse::Param(FCommandLine::Get(),TEXT("UrbanTraversal")) ? 600 : 90);
}

void AUrbanWalker::Credits()
{
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    City->bCredits = !City->bCredits;
}

void AUrbanWalker::Mute()
{
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    City->bMuted = !City->bMuted;
}

void AUrbanWalker::Graphics()
{
    if (Capture->Recording()) return;
    if (auto* Settings = UGameUserSettings::GetGameUserSettings())
    {
        Settings->SetOverallScalabilityLevel((Settings->GetOverallScalabilityLevel()+1)%5);
        Settings->ApplyNonResolutionSettings();
        Settings->SaveSettings();
    }
}
