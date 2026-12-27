#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UrbanSky.generated.h"

class ADirectionalLight;
class UNiagaraComponent;
class UPointLightComponent;
class UMaterialParameterCollection;
struct FUrbanWeather;

UCLASS()
class URBANX_API AUrbanSky : public AActor
{
    GENERATED_BODY()
public:
    AUrbanSky();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
    UPROPERTY(EditAnywhere,Category="UrbanX") FDateTime StartUTC = FDateTime(2026,6,21,5,30);
    UPROPERTY(EditAnywhere,Category="UrbanX") TObjectPtr<UMaterialParameterCollection> SurfaceControls;
    UPROPERTY(VisibleAnywhere,Category="UrbanX") TObjectPtr<UNiagaraComponent> Precipitation;
private:
    UPROPERTY() TObjectPtr<ADirectionalLight> SunActor;
    UPROPERTY() TArray<TObjectPtr<UPointLightComponent>> ShopLights;
    TSharedPtr<FUrbanWeather> State;
};
