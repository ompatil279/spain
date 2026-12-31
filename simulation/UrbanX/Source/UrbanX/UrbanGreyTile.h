#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UrbanGreyTile.generated.h"

class UProceduralMeshComponent;
class UBoxComponent;
class UMaterialInterface;
class AUrbanPedestrian;

UCLASS()
class URBANX_API AUrbanGreyTile : public AActor
{
    GENERATED_BODY()
public:
    AUrbanGreyTile();
    UPROPERTY(EditAnywhere, Category="UrbanX") bool bShells = false;
    UPROPERTY(EditAnywhere, Category="UrbanX") bool bRoads = false;
    UPROPERTY(EditAnywhere, Category="UrbanX") TMap<FString,TObjectPtr<UMaterialInterface>> Materials;
protected:
    virtual void BeginPlay() override;
    virtual void EndPlay(const EEndPlayReason::Type Reason) override;
    virtual void Tick(float Seconds) override;
private:
    UPROPERTY() TMap<FName,TObjectPtr<AUrbanPedestrian>> Staff;
    UPROPERTY() TMap<FName,TObjectPtr<USceneComponent>> Pickups;
    UPROPERTY() TObjectPtr<UStaticMesh> Cylinder;
    void BuildPickup(FName Tag,const FTransform& Counter);
    void RefreshPickups(const class UUrbanWorld& City);
    friend class FUrbanPilotTest;
    UPROPERTY() TArray<TObjectPtr<AUrbanPedestrian>> Customers;
    TMap<FName,FTransform> ShopOrigins;
    TMap<FName,int32> FirstCustomer;
    void SpawnCustomers(FName Tag,const FTransform& Counter);
    void RefreshCustomers(const UUrbanWorld& City);
    void SpawnStaff(FName Tag,const FTransform& Counter);
    bool BuildCorner(const TSharedPtr<class FJsonObject>& Data);
    UPROPERTY() TObjectPtr<class UStaticMesh> Cube;
    bool BuildTile(const FString& Path);
    UPROPERTY() TObjectPtr<UBoxComponent> BoundsBox;
    UPROPERTY() TObjectPtr<UProceduralMeshComponent> Surface;
    UPROPERTY() TObjectPtr<UMaterialInterface> Base;
};
