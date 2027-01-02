#pragma once
#include "CoreMinimal.h"
#include "GameFramework/Actor.h"
#include "UrbanPedestrian.generated.h"

class UStaticMeshComponent;
class UPoseableMeshComponent;
struct FUrbanSkinBinding;
namespace UrbanX { enum class Counter; enum class Service; struct PlazaGait; struct WalkerAttention; }

// Plaza skin with a segmented fallback for missing assets and non-plaza roles.
UCLASS()
class URBANX_API AUrbanPedestrian : public AActor
{
    GENERATED_BODY()
public:
    AUrbanPedestrian();
    void Pose(double TravelCm,int32 Id,double GaitWeight=-1.,const UrbanX::WalkerAttention* Attention=nullptr);
    void PoseStaff(UrbanX::Counter Counter,UrbanX::Service Phase,int64 Tick,double Blend);
private:
    friend class FUrbanPilotTest;
    UPROPERTY() TObjectPtr<UPoseableMeshComponent> Skin;
    TSharedPtr<FUrbanSkinBinding> Binding;
    int32 TriedVariant=-1;
    bool TrySkin(int32 Id,const UrbanX::PlazaGait& Gait,double Left,double Right,double GaitWeight,
                 const UrbanX::WalkerAttention* Attention);
    void ShowSkin(bool Enabled);
    UPROPERTY() TArray<TObjectPtr<UStaticMeshComponent>> Parts;
    void Segment(int32 Index, FVector A, FVector B, double Radius);
    bool bTinted = false;
};
