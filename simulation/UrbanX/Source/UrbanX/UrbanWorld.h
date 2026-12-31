#pragma once
#include "CoreMinimal.h"
#include "Subsystems/WorldSubsystem.h"
#include "UrbanWorld.generated.h"

DECLARE_LOG_CATEGORY_EXTERN(LogUrbanX,Log,All);
class UInstancedStaticMeshComponent;
struct FUrbanState;
namespace UrbanX { enum class Service; struct QueueFrame; }

UCLASS()
class URBANX_API UUrbanWorld : public UTickableWorldSubsystem
{
    GENERATED_BODY()
public:
    virtual void Initialize(FSubsystemCollectionBase& Collection) override;
    virtual void Deinitialize() override;
    virtual void Tick(float DeltaTime) override;
    virtual TStatId GetStatId() const override;
    UFUNCTION(BlueprintPure,Category="UrbanX") int64 SimulationTick() const;
    double SimulationBlend() const;
    double Speed() const;
    void ChangeSpeed(double Factor);
    void SkipSeconds(int32 Delta);
    int32 ShopMinute = -1;
    FString ShopInteraction(FName CounterTag, bool bUse);
    UrbanX::QueueFrame SampleQueue(FName CounterTag,const FTransform& Frame) const;
    UrbanX::Service StaffService(FName CounterTag) const;
    FString SignalState;
    FString WeatherState;
    int32 ActorBands[5] = {};
    int32 CrowdCount = 0;
    bool bWetNightProfile = false;
    float RainFraction = 0;
    float WindMps = 0;
    bool bCredits = false;
    bool bMuted = false;
    int32 DesiredWeather = 0;
    int32 ViewTime = 0;
    UFUNCTION(BlueprintPure,Category="UrbanX") bool IsFrozen() const;
    UFUNCTION(BlueprintPure,Category="UrbanX") bool HasCity() const;
    UFUNCTION(BlueprintCallable,Category="UrbanX") void ToggleFreeze();
    UFUNCTION(BlueprintCallable,Category="UrbanX") void SingleStep();
    UFUNCTION(BlueprintCallable,Category="UrbanX") void ResetClock();
    void AddLines(UInstancedStaticMeshComponent& Mesh, int32 East, int32 North, bool Buildings) const;
private:
    TSharedPtr<FUrbanState> State;
};
