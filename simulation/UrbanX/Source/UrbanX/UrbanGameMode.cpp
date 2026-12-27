#include "UrbanGameMode.h"
#include "UrbanWorld.h"
#include "UrbanCapture.h"
#include "Camera/CameraComponent.h"
#include "Components/CapsuleComponent.h"
#include "Engine/LocalPlayer.h"
#include "Engine/World.h"
#include "EnhancedInputComponent.h"
#include "EnhancedInputSubsystems.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "InputAction.h"
#include "InputMappingContext.h"
#include "Kismet/GameplayStatics.h"
#include "City.hpp"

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
    Enhanced->BindAction(Action(EKeys::W),ETriggerEvent::Triggered,this,&AUrbanWalker::Forward);
    Enhanced->BindAction(Action(EKeys::S),ETriggerEvent::Triggered,this,&AUrbanWalker::Back);
    Enhanced->BindAction(Action(EKeys::A),ETriggerEvent::Triggered,this,&AUrbanWalker::Left);
    Enhanced->BindAction(Action(EKeys::D),ETriggerEvent::Triggered,this,&AUrbanWalker::Right);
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
    Enhanced->BindAction(Action(EKeys::F9),ETriggerEvent::Started,this,&AUrbanWalker::Take);
    Enhanced->BindAction(Action(EKeys::F10),ETriggerEvent::Started,this,&AUrbanWalker::Profile);
    InputSystem->AddMappingContext(Mapping,0);
    UE_LOG(LogUrbanX,Display,TEXT("Walker ready at %s"),*GetActorLocation().ToString());
}

void AUrbanWalker::Forward() { AddMovementInput(GetActorForwardVector()); }
void AUrbanWalker::Back() { AddMovementInput(GetActorForwardVector(),-1); }
void AUrbanWalker::Left() { AddMovementInput(GetActorRightVector(),-1); }
void AUrbanWalker::Right() { AddMovementInput(GetActorRightVector()); }
void AUrbanWalker::Turn(const FInputActionValue& Value) { AddControllerYawInput(Value.Get<float>()); }
void AUrbanWalker::Look(const FInputActionValue& Value) { AddControllerPitchInput(-Value.Get<float>()); }
void AUrbanWalker::Freeze() { GetWorld()->GetSubsystem<UUrbanWorld>()->ToggleFreeze(); }
void AUrbanWalker::Step() { GetWorld()->GetSubsystem<UUrbanWorld>()->SingleStep(); }

void AUrbanWalker::Restart()
{
    UGameplayStatics::OpenLevel(this,FName(*UGameplayStatics::GetCurrentLevelName(this,true)));
}

void AUrbanWalker::ToggleDisplay()
{
    if (auto* PC = Cast<APlayerController>(GetController()))
        if (auto* Display = PC->GetHUD()) Display->ShowHUD();
}

void AUrbanHUD::DrawHUD()
{
    Super::DrawHUD();
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    auto* Pawn = GetOwningPawn();
    if (!City || !Pawn || !Canvas) return;
    const FVector P = Pawn->GetActorLocation();
    DrawRect(FLinearColor(0,0,0,.78f),16,16,630,168);
    DrawText(FString::Printf(TEXT("URBANX  |  %s  |  tick %lld  %s"),
        City->HasCity()?TEXT("EIXAMPLE REVIEW"):TEXT("INVALID GIS"),City->SimulationTick(),
        City->IsFrozen()?TEXT("PAUSED"):TEXT("20 Hz")),FLinearColor::Yellow,28,22);
    DrawText(FString::Printf(TEXT("EPSG:25831   E %.3f   N %.3f   |   X %.0f   Y %.0f cm"),
        UrbanX::OriginEast+P.Y/100,UrbanX::OriginNorth+P.X/100,P.X,P.Y),FLinearColor::White,28,42);
    DrawText(TEXT("Girona / Consell de Cent   |   node 11142084213 = (0,0)   |   +X north"),FLinearColor::White,28,62);
    DrawText(TEXT("WASD move   Mouse look   P pause   . step   R restart   H HUD"),FLinearColor::White,28,82);
    DrawText(FString::Printf(TEXT("Speed %.2fx   |   Arrows up/down speed, left/right seek 5 s"),City->Speed()),FLinearColor::White,28,122);
    DrawText(City->SignalState,FLinearColor::Yellow,28,142);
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

void AUrbanWalker::Take() { Capture->Start(60); }
void AUrbanWalker::Profile() { Capture->Start(90); }
