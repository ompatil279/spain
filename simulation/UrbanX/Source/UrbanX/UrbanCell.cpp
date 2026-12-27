#include "UrbanCell.h"
#include "UrbanWorld.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Engine/StaticMesh.h"
#include "Engine/World.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "UObject/ConstructorHelpers.h"

AUrbanCell::AUrbanCell()
{
    Extent = CreateDefaultSubobject<UBoxComponent>(TEXT("CellExtent"));
    SetRootComponent(Extent);
    Extent->SetBoxExtent(FVector(3200,3200,5));
    Extent->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Extent->SetCanEverAffectNavigation(false);
    Lines = CreateDefaultSubobject<UInstancedStaticMeshComponent>(TEXT("ReviewLines"));
    Lines->SetupAttachment(Extent);
    Lines->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    Lines->SetCanEverAffectNavigation(false);
    Lines->SetCastShadow(false);
    static ConstructorHelpers::FObjectFinder<UStaticMesh> Cube(TEXT("/Engine/BasicShapes/Cube.Cube"));
    if (Cube.Succeeded()) Lines->SetStaticMesh(Cube.Object);
}

void AUrbanCell::BeginPlay()
{
    Super::BeginPlay();
    if (auto* Material = Lines->CreateDynamicMaterialInstance(0))
        Material->SetVectorParameterValue(TEXT("Color"),bBuildingOverlay ?
            FLinearColor(.02f,.22f,.29f) : FLinearColor(.94f,.37f,.06f));
    const FVector Center = GetActorLocation();
    if (auto* City = GetWorld()->GetSubsystem<UUrbanWorld>())
        City->AddLines(*Lines,FMath::FloorToInt(Center.Y/6400.),FMath::FloorToInt(Center.X/6400.),bBuildingOverlay);
}
