#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UrbanTraffic.generated.h"

struct FTrafficLoad;
class UStaticMeshComponent;
class UStaticMesh;
class UMaterialInterface;

UCLASS()
class URBANX_API AUrbanVehicle : public AActor
{
    GENERATED_BODY()
public:
    AUrbanVehicle();
    void Display(int32 Kind, double Length, double Travel, double Steer, int32 Flags);
private:
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Body;
    UPROPERTY() TObjectPtr<UStaticMeshComponent> Cabin;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Wheels;
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Lamps;
    UPROPERTY() TObjectPtr<UMaterialInterface> Paint;
    int32 LastKind = -1;
};

UCLASS()
class URBANX_API AUrbanTraffic : public AActor
{
    GENERATED_BODY()
public:
    AUrbanTraffic();
    virtual void BeginPlay() override;
    virtual void Tick(float DeltaSeconds) override;
private:
    TSharedPtr<FTrafficLoad> Load;
    UPROPERTY() TObjectPtr<class UUrbanStreetSound> StreetSound;
    UPROPERTY() TArray<TObjectPtr<AUrbanVehicle>> Pool;
    UPROPERTY() TArray<TObjectPtr<class AUrbanPedestrian>> Pedestrians;
    bool Support(const FVector& At,FVector& Hit,bool Plaza=false) const;
};
