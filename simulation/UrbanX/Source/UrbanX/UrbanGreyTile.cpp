#include "UrbanGreyTile.h"
#include "UrbanWorld.h"
#include "Components/BoxComponent.h"
#include "Dom/JsonObject.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/ConstructorHelpers.h"

AUrbanGreyTile::AUrbanGreyTile()
{
    BoundsBox = CreateDefaultSubobject<UBoxComponent>(TEXT("StreamingBounds"));
    SetRootComponent(BoundsBox);
    BoundsBox->SetBoxExtent(FVector(3200,3200,4000));
    BoundsBox->SetCollisionEnabled(ECollisionEnabled::NoCollision);
    BoundsBox->SetCanEverAffectNavigation(false);
    Surface = CreateDefaultSubobject<UProceduralMeshComponent>(TEXT("Surface"));
    Surface->SetupAttachment(BoundsBox);
    Surface->SetCollisionProfileName(TEXT("BlockAll"));
    Surface->bUseComplexAsSimpleCollision = true;
    Surface->bUseAsyncCooking = false;
    static ConstructorHelpers::FObjectFinder<UMaterialInterface> M(TEXT("/Engine/BasicShapes/BasicShapeMaterial.BasicShapeMaterial"));
    Base = M.Object;
}

void AUrbanGreyTile::BeginPlay()
{
    Super::BeginPlay();
    const FVector Center = GetActorLocation();
    const FString Name = FString::Printf(TEXT("E%d_N%d.json"),FMath::FloorToInt(Center.Y/6400.),FMath::FloorToInt(Center.X/6400.));
    if (!BuildTile(FPaths::ProjectContentDir()/TEXT("UrbanXData/Grey")/Name))
    {
        Surface->ClearAllMeshSections();
        UE_LOG(LogUrbanX,Error,TEXT("Rejected greybox tile %s"),*Name);
    }
}

bool AUrbanGreyTile::BuildTile(const FString& Path)
{
    FString Text;
    if (!FFileHelper::LoadFileToString(Text,*Path) || Text.Len()>250000) return false;
    TSharedPtr<FJsonObject> Data;
    const TArray<TSharedPtr<FJsonValue>>* Points = nullptr;
    const TSharedPtr<FJsonObject>* Faces = nullptr;
    if (!FJsonSerializer::Deserialize(TJsonReaderFactory<>::Create(Text),Data) || !Data ||
        !Data->TryGetArrayField(TEXT("vertices"),Points) || !Data->TryGetObjectField(TEXT("faces"),Faces)) return false;
    TArray<FVector> Positions;
    for (const auto& Point : *Points)
    {
        const TArray<TSharedPtr<FJsonValue>>* P = nullptr;
        double E,N,Z;
        if (!Point->TryGetArray(P) || P->Num()!=3 || !(*P)[0]->TryGetNumber(E) ||
            !(*P)[1]->TryGetNumber(N) || !(*P)[2]->TryGetNumber(Z)) return false;
        const FVector V = FVector(N,E,Z)*100 - GetActorLocation();
        if (V.ContainsNaN() || FMath::Abs(V.X)>3201 || FMath::Abs(V.Y)>3201 || FMath::Abs(V.Z)>15000) return false;
        Positions.Add(V);
    }
    static const TMap<FString,FLinearColor> Colors = {
        {TEXT("ground"),{.24f,.23f,.20f}}, {TEXT("road"),{.09f,.10f,.11f}},
        {TEXT("pavement"),{.48f,.44f,.40f}}, {TEXT("shared"),{.55f,.43f,.32f}},
        {TEXT("cycle"),{.16f,.32f,.22f}}, {TEXT("crossing"),{.68f,.68f,.63f}},
        {TEXT("curb"),{.62f,.57f,.51f}}, {TEXT("ramp"),{.58f,.53f,.47f}},
        {TEXT("roof"),{.43f,.22f,.13f}}, {TEXT("wall"),{.76f,.65f,.51f}}};
    int32 Section = 0;
    for (const auto& Pair : (*Faces)->Values)
    {
        const FString& Key = Pair.Key;
        const bool Shell = Key==TEXT("wall") || Key==TEXT("roof");
        if (!Colors.Contains(Key)) return false;
        if (Shell!=bShells || (!Shell && bRoads!=(Key!=TEXT("ground")))) continue;
        const TArray<TSharedPtr<FJsonValue>>* Indices = nullptr;
        if (!Pair.Value->TryGetArray(Indices) || Indices->Num()%3) return false;
        TArray<FVector> Verts, Normals;
        TArray<int32> Order;
        TArray<FVector2D> UV;
        for (const auto& Value : *Indices)
        {
            int32 Index;
            if (!Value->TryGetNumber(Index) || !Positions.IsValidIndex(Index)) return false;
            Order.Add(Verts.Add(Positions[Index]));
        }
        for (int32 I=0; I<Verts.Num(); I+=3)
        {
            const FVector Normal = FVector::CrossProduct(Verts[I+2]-Verts[I],Verts[I+1]-Verts[I]).GetSafeNormal();
            for (int32 J=0; J<3; ++J)
            {
                Normals.Add(Normal);
                const FVector P = (Verts[I+J]+GetActorLocation())/100;
                if (Key==TEXT("wall")) UV.Emplace(P.X*Normal.Y-P.Y*Normal.X,-P.Z);
                else UV.Emplace(P.Y,-P.X);
            }
        }
        Surface->CreateMeshSection(Section,Verts,Order,Normals,UV,TArray<FColor>(),TArray<FProcMeshTangent>(),true);
        if (Materials.FindRef(Key)) Surface->SetMaterial(Section,Materials.FindRef(Key));
        else if (Base)
        {
            auto* Mat = UMaterialInstanceDynamic::Create(Base,this);
            Mat->SetVectorParameterValue(TEXT("Color"),Colors[Key]);
            Surface->SetMaterial(Section,Mat);
        }
        ++Section;
    }
    return true;
}
