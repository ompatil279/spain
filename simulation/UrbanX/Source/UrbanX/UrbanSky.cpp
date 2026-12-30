#include "UrbanSky.h"
#include "UrbanWorld.h"
#include "Atmosphere.hpp"
#include "Components/DirectionalLightComponent.h"
#include "Components/PointLightComponent.h"
#include "Engine/DirectionalLight.h"
#include "Engine/World.h"
#include "EngineUtils.h"
#include "Camera/PlayerCameraManager.h"
#include "GameFramework/Pawn.h"
#include "Kismet/GameplayStatics.h"
#include "Materials/MaterialParameterCollection.h"
#include "Materials/MaterialParameterCollectionInstance.h"
#include "NiagaraComponent.h"

struct FUrbanWeather
{
    UrbanX::WeatherTrack Track;
    int32 Preset=0;
};

AUrbanSky::AUrbanSky()
{
    SetRootComponent(CreateDefaultSubobject<USceneComponent>(TEXT("WeatherRoot")));
    Precipitation = CreateDefaultSubobject<UNiagaraComponent>(TEXT("Precipitation"));
    Precipitation->SetupAttachment(GetRootComponent());
    Precipitation->SetAutoActivate(false);
    for (int32 I=0; I<2; ++I)
    {
        auto* Lamp = CreateDefaultSubobject<UPointLightComponent>(FName(*FString::Printf(TEXT("Interior%d"),I)));
        Lamp->SetupAttachment(GetRootComponent());
        Lamp->SetMobility(EComponentMobility::Movable);
        Lamp->SetRelativeLocation(I==0 ? FVector(-905,-2760,310) : FVector(308,-2790,320));
        Lamp->SetLightColor(FLinearColor(1,.61f,.32f));
        Lamp->SetAttenuationRadius(430);
        Lamp->SetCastShadows(true);
        ShopLights.Add(Lamp);
    }
    PrimaryActorTick.bCanEverTick = true;
    PrimaryActorTick.TickInterval = .1f;
}

void AUrbanSky::BeginPlay()
{
    Super::BeginPlay();
    State = MakeShared<FUrbanWeather>();
    for (TActorIterator<ADirectionalLight> It(GetWorld()); It; ++It)
    {
        SunActor = *It;
        break;
    }
    if (!SunActor) UE_LOG(LogUrbanX,Warning,TEXT("No directional light found"));
}

void AUrbanSky::Tick(float DeltaSeconds)
{
    Super::Tick(DeltaSeconds);
    auto* City = GetWorld()->GetSubsystem<UUrbanWorld>();
    if (!State || !City) return;
    const int64 Step = City->SimulationTick();
    if (City->DesiredWeather!=State->Preset && State->Track.change(Step,City->DesiredWeather))
        State->Preset = City->DesiredWeather;
    const auto Conditions = State->Track.sample(Step);
    City->RainFraction = Conditions.rain/18.;
    City->WindMps = Conditions.wind;
    constexpr int32 Offsets[] = {0,390,825};
    const FDateTime Now = StartUTC+FTimespan::FromMinutes(City->bWetNightProfile ? 990 : Offsets[City->ViewTime])+FTimespan::FromSeconds(Step*.05);
    // Fixed CEST offset for the June pilot, following the active lighting profile.
    City->ShopMinute = ((Now.GetHour()+2)%24)*60 + Now.GetMinute();
    const auto Light = UrbanX::sun(Now.GetDayOfYear(),FDateTime::IsLeapYear(Now.GetYear()),Now.GetTimeOfDay().GetTotalHours());
    if (!Light) return;
    const double Elevation = Light->altitude;
    if (SunActor)
    {
        SunActor->SetActorRotation(FRotator(-Elevation,Light->azimuth+180.,0));
        const float Sunlight = 8.f*FMath::Clamp(float(Elevation/12.),0.f,1.f)*(1.f-.89f*float(Conditions.cloud));
        SunActor->GetLightComponent()->SetIntensity(Sunlight);
    }
    for (auto* Lamp : {ShopLights[0].Get(),ShopLights[1].Get()})
        Lamp->SetIntensity(Elevation<9 ? 1800.f : 650.f);
    if (SurfaceControls)
    {
        auto* Instance = GetWorld()->GetParameterCollectionInstance(SurfaceControls);
        Instance->SetScalarParameterValue(TEXT("Wetness"),Conditions.wet);
        Instance->SetScalarParameterValue(TEXT("WindMps"),Conditions.wind);
        Instance->SetScalarParameterValue(TEXT("RainMmH"),Conditions.rain);
    }
    if (auto* Camera = UGameplayStatics::GetPlayerCameraManager(this,0))
    {
        const FVector Eye = Camera->GetCameraLocation();
        FCollisionQueryParams Query;
        Query.AddIgnoredActor(UGameplayStatics::GetPlayerPawn(this,0));
        const bool Roof = GetWorld()->LineTraceTestByChannel(Eye,Eye+FVector(0,0,20000),ECC_Visibility,Query);
        Precipitation->SetWorldLocation(Eye+FVector(0,0,400));
        Precipitation->SetVariableFloat(TEXT("User.RainMmH"),Roof ? 0.f : float(Conditions.rain));
        Precipitation->SetVariableFloat(TEXT("User.WindMps"),Conditions.wind);
        if (Precipitation->GetAsset())
        {
            if (Conditions.rain>0 && !Roof && !Precipitation->IsActive()) Precipitation->Activate();
            if (Roof || Conditions.rain<=0) Precipitation->DeactivateImmediate();
            Precipitation->SetPaused(City->IsFrozen());
        }
    }
    City->WeatherState = FString::Printf(TEXT("T %02d:%02d UTC   V rain %.1f mm/h   wet %.0f%%   wind %.1f m/s   |   visual scenario"),
        Now.GetHour(),Now.GetMinute(),Conditions.rain,Conditions.wet*100,Conditions.wind);
}
