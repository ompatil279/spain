#include "UrbanGreyTile.h"
#include "UrbanWorld.h"
#include "UrbanPedestrian.h"
#include "ShopStaff.hpp"
#include "ShopQueue.hpp"
#include "Pickup.hpp"
#include "Components/StaticMeshComponent.h"
#include "Engine/World.h"
#include "Components/BoxComponent.h"
#include "Components/InstancedStaticMeshComponent.h"
#include "Components/TextRenderComponent.h"
#include "Engine/StaticMesh.h"
#include "Dom/JsonObject.h"
#include "Materials/MaterialInstanceDynamic.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "ProceduralMeshComponent.h"
#include "Serialization/JsonSerializer.h"
#include "UObject/ConstructorHelpers.h"

AUrbanGreyTile::AUrbanGreyTile()
{
    PrimaryActorTick.bCanEverTick=true;
    PrimaryActorTick.bStartWithTickEnabled=false;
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
    static ConstructorHelpers::FObjectFinder<UStaticMesh> BoxMesh(TEXT("/Engine/BasicShapes/Cube.Cube"));
    Cube = BoxMesh.Object;
    static ConstructorHelpers::FObjectFinder<UStaticMesh> CupMesh(TEXT("/Engine/BasicShapes/Cylinder.Cylinder"));
    Cylinder = CupMesh.Object;
}

void AUrbanGreyTile::BeginPlay()
{
    Super::BeginPlay();
    const FVector Center = GetActorLocation();
    const FString Name = FString::Printf(TEXT("E%d_N%d.json"),FMath::FloorToInt(Center.Y/6400.),FMath::FloorToInt(Center.X/6400.));
    const FString Root = FPaths::ProjectContentDir()/TEXT("UrbanXData");
    const FString Corner = Root/TEXT("Corner")/Name;
    const bool Override = bShells && FPaths::FileExists(Root/TEXT("Corner/E-1_N-1.json"))
        && FPaths::FileExists(Root/TEXT("Corner/E-1_N0.json")) && FPaths::FileExists(Corner);
    if (!BuildTile(Override ? Corner : Root/TEXT("Grey")/Name))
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
    return !bShells || !Data->HasField(TEXT("instances")) || BuildCorner(Data);
}

bool AUrbanGreyTile::BuildCorner(const TSharedPtr<FJsonObject>& Data)
{
    double Yaw;
    const TSharedPtr<FJsonObject>* Groups = nullptr;
    const TArray<TSharedPtr<FJsonValue>>* Signs = nullptr;
    if (!Cube || !Base || !Data->TryGetNumberField(TEXT("yaw"),Yaw) || !FMath::IsFinite(Yaw) ||
        !Data->TryGetObjectField(TEXT("instances"),Groups) || !Data->TryGetArrayField(TEXT("signs"),Signs)) return false;
    static const TMap<FString,FLinearColor> Palette = {
        {TEXT("plaster"),{.73f,.49f,.27f}}, {TEXT("stone"),{.81f,.68f,.52f}},
        {TEXT("basalt"),{.19f,.16f,.13f}}, {TEXT("wood"),{.115f,.054f,.027f}},
        {TEXT("tile"),{.39f,.18f,.095f}}, {TEXT("glass"),{.11f,.19f,.24f}},
        {TEXT("iron"),{.035f,.038f,.04f}}, {TEXT("shutter"),{.053f,.135f,.114f}},
        {TEXT("slat"),{.083f,.178f,.14f}}, {TEXT("curtain"),{.93f,.83f,.68f}},
        {TEXT("light"),{1.f,.75f,.43f}}};
    TMap<FString,TArray<FTransform>> Batches;
    TArray<TPair<FString,FVector>> Labels;
    for (const auto& Pair : (*Groups)->Values)
    {
        FString Slot = Pair.Key;
        Slot.RemoveFromEnd(TEXT("_solid"));
        if (Slot==TEXT("cafe_counter") || Slot==TEXT("books_counter")) Slot=TEXT("wood");
        const TArray<TSharedPtr<FJsonValue>>* Items = nullptr;
        if (!Palette.Contains(Slot) || !Pair.Value->TryGetArray(Items)) return false;
        auto& Batch = Batches.Add(Pair.Key);
        for (const auto& Item : *Items)
        {
            const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
            if (!Item->TryGetArray(Row) || Row->Num()!=6) return false;
            double V[6];
            for (int32 I=0; I<6; ++I)
                if (!(*Row)[I]->TryGetNumber(V[I]) || !FMath::IsFinite(V[I]) ||
                    FMath::Abs(V[I])>64 || (I>=3 && V[I]<=0)) return false;
            Batch.Emplace(FRotator(0,Yaw,0),FVector(V[1],V[0],V[2])*100,FVector(V[3],V[4],V[5]));
        }
    }
    for (const auto& Sign : *Signs)
    {
        const TSharedPtr<FJsonObject>* Entry = nullptr;
        const TArray<TSharedPtr<FJsonValue>>* Row = nullptr;
        FString Label;
        double X,Y,Z;
        if (!Sign->TryGetObject(Entry) || !(*Entry)->TryGetStringField(TEXT("label"),Label) ||
            !(*Entry)->TryGetArrayField(TEXT("position"),Row) || Row->Num()!=3 ||
            !(*Row)[1]->TryGetNumber(X) || !(*Row)[0]->TryGetNumber(Y) || !(*Row)[2]->TryGetNumber(Z)) return false;
        Labels.Emplace(Label,FVector(X,Y,Z)*100);
    }
    for (const auto& Pair : Batches)
    {
        FString Slot = Pair.Key;
        const bool Solid = Slot.RemoveFromEnd(TEXT("_solid"));
        auto* Mesh = NewObject<UInstancedStaticMeshComponent>(this);
        if (Solid && (Slot==TEXT("cafe_counter") || Slot==TEXT("books_counter")))
        {
            Mesh->ComponentTags.Add(FName(*Slot));
            Slot=TEXT("wood");
        }
        Mesh->SetupAttachment(BoundsBox);
        Mesh->SetStaticMesh(Cube);
        Mesh->SetCollisionProfileName(Solid ? TEXT("BlockAll") : TEXT("NoCollision"));
        Mesh->SetCanEverAffectNavigation(Solid);
        if (Materials.FindRef(Slot)) Mesh->SetMaterial(0,Materials.FindRef(Slot));
        else
        {
            auto* Mat = UMaterialInstanceDynamic::Create(Base,this);
            Mat->SetVectorParameterValue(TEXT("Color"),Palette[Slot]);
            Mesh->SetMaterial(0,Mat);
        }
        Mesh->RegisterComponent();
        Mesh->AddInstances(Pair.Value,false,true,Solid);
        if (Mesh->ComponentTags.Num()==1 && Pair.Value.Num()==1)
        {
            BuildPickup(Mesh->ComponentTags[0],Pair.Value[0]);
            SpawnStaff(Mesh->ComponentTags[0],Pair.Value[0]);
            SpawnCustomers(Mesh->ComponentTags[0],Pair.Value[0]);
        }
    }
    for (const auto& Pair : Labels)
    {
        auto* Sign = NewObject<UTextRenderComponent>(this);
        Sign->SetupAttachment(BoundsBox);
        Sign->SetText(FText::FromString(Pair.Key));
        Sign->SetHorizontalAlignment(EHTA_Center);
        Sign->SetVerticalAlignment(EVRTA_TextCenter);
        Sign->SetWorldSize(22);
        Sign->RegisterComponent();
        Sign->SetWorldLocationAndRotation(Pair.Value,FRotator(0,Yaw+90,0));
    }
    return true;
}

void AUrbanGreyTile::SpawnStaff(FName Tag,const FTransform& Counter)
{
    if (Staff.Contains(Tag)) return;
    // The counter transform uses the same world-space frame as AddInstances.
    const FVector Front=Counter.GetUnitAxis(EAxis::Y);
    const double Offset=Tag==FName(TEXT("cafe_counter")) ? -55. : 0.;
    const FVector Foot=Counter.GetLocation()-Front*80+Counter.GetUnitAxis(EAxis::X)*Offset
        -FVector(0,0,Counter.GetScale3D().Z*50);
    FActorSpawnParameters Params;
    Params.Owner=this;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    if (auto* Employee=GetWorld()->SpawnActor<AUrbanPedestrian>(Foot,Front.Rotation(),Params))
    {
        Employee->SetActorHiddenInGame(true);
        Employee->Tags.Add(TEXT("UrbanShopStaff"));
        Staff.Add(Tag,Employee);
        SetActorTickEnabled(true);
    }
}

void AUrbanGreyTile::Tick(float Seconds)
{
    Super::Tick(Seconds);
    auto* City=GetWorld()->GetSubsystem<UUrbanWorld>();
    if (!City) return;
    RefreshPickups(*City);
    RefreshCustomers(*City);
}

void AUrbanGreyTile::EndPlay(const EEndPlayReason::Type Reason)
{
    for (const auto& Pair : Staff)
        if (IsValid(Pair.Value)) Pair.Value->Destroy();
    Staff.Empty();
    for (const auto& Actor : Customers)
        if (IsValid(Actor)) Actor->Destroy();
    Customers.Empty();
    FirstCustomer.Empty();
    ShopOrigins.Empty();
    Super::EndPlay(Reason);
}

void AUrbanGreyTile::BuildPickup(FName Tag,const FTransform& Counter)
{
    if (Pickups.Contains(Tag)) return;
    const bool bCafe=Tag==FName(TEXT("cafe_counter"));
    if (bCafe && !Cylinder)
    {
        UE_LOG(LogUrbanX,Error,TEXT("Missing cylinder mesh for coffee pickup"));
        return;
    }
    const auto Kind=bCafe ? UrbanX::Counter::Cafe : UrbanX::Counter::Books;
    auto* Anchor=NewObject<USceneComponent>(this);
    Anchor->SetupAttachment(BoundsBox);
    Anchor->RegisterComponent();
    // Use the counter axes without inheriting the nonuniform block scale.
    const double Top=Counter.GetScale3D().Z*50.+UrbanX::pickupLift(Kind);
    Anchor->SetWorldLocationAndRotation(Counter.GetLocation()+FVector(0,0,Top),Counter.GetRotation());
    Anchor->SetVisibility(false);
    for (const auto& Part : UrbanX::pickupParts(Kind))
    {
        auto* Piece=NewObject<UStaticMeshComponent>(this);
        Piece->SetupAttachment(Anchor);
        Piece->SetStaticMesh(Part.round ? Cylinder.Get() : Cube.Get());
        Piece->SetCollisionEnabled(ECollisionEnabled::NoCollision);
        Piece->SetCanEverAffectNavigation(false);
        Piece->SetRelativeLocation(FVector(Part.x,Part.y,Part.z));
        Piece->SetRelativeScale3D(FVector(Part.width,Part.depth,Part.height)/100.);
        Piece->SetVisibility(false);
        auto* Mat=UMaterialInstanceDynamic::Create(Base,this);
        Mat->SetVectorParameterValue(TEXT("Color"),FLinearColor(Part.red,Part.green,Part.blue));
        Piece->SetMaterial(0,Mat);
        Piece->RegisterComponent();
    }
    Pickups.Add(Tag,Anchor);
    SetActorTickEnabled(true);
}

void AUrbanGreyTile::RefreshPickups(const UUrbanWorld& City)
{
    for (const auto& Pair : Pickups)
    {
        const bool bReady=UrbanX::showPickup(City.StaffService(Pair.Key));
        if (Pair.Value->IsVisible()!=bReady) Pair.Value->SetVisibility(bReady,true);
    }
}

void AUrbanGreyTile::SpawnCustomers(FName Tag,const FTransform& Counter)
{
    if (FirstCustomer.Contains(Tag)) return;
    const FVector Floor=Counter.GetLocation()-FVector(0,0,Counter.GetScale3D().Z*50);
    ShopOrigins.Add(Tag,FTransform(Counter.GetRotation(),Floor));
    FirstCustomer.Add(Tag,Customers.Num());
    FActorSpawnParameters Params;
    Params.Owner=this;
    Params.SpawnCollisionHandlingOverride=ESpawnActorCollisionHandlingMethod::AlwaysSpawn;
    for (int32 Slot=0;Slot<2;++Slot)
    {
        auto* Actor=GetWorld()->SpawnActor<AUrbanPedestrian>(Floor,FRotator::ZeroRotator,Params);
        Customers.Add(Actor);
        if (!Actor) continue;
        Actor->SetActorHiddenInGame(true);
        Actor->Tags.Add(TEXT("UrbanShopCustomer"));
    }
    SetActorTickEnabled(true);
}

void AUrbanGreyTile::RefreshCustomers(const UUrbanWorld& City)
{
    using UrbanX::Visit;
    const int64 Step=City.SimulationTick();
    const double Blend=City.SimulationBlend();
    for (const auto& Pair : FirstCustomer)
    {
        const auto Kind=Pair.Key==FName(TEXT("cafe_counter")) ? UrbanX::Counter::Cafe : UrbanX::Counter::Books;
        const auto Queue=UrbanX::shopQueue(Kind,Step,Blend,City.HasCity() ? City.ShopMinute : -1);
        const auto& Frame=ShopOrigins.FindChecked(Pair.Key);
        if (auto* Employee=Staff.FindRef(Pair.Key).Get(); IsValid(Employee))
            Employee->PoseStaff(Kind,UrbanX::employeePhase(City.StaffService(Pair.Key),Queue),Step,Blend);
        for (int32 Slot=0;Slot<2;++Slot)
        {
            auto* Actor=Customers[Pair.Value+Slot].Get();
            if (!IsValid(Actor)) continue;
            const auto& P=Queue.people[Slot];
            Actor->SetActorHiddenInGame(P.action==Visit::Away);
            if (P.action==Visit::Away) continue;
            const FVector Position=Frame.TransformPosition(FVector(P.x,P.y,0));
            const FVector Facing=Frame.TransformVectorNoScale(FVector(P.dx,P.dy,0));
            Actor->SetActorLocationAndRotation(Position,Facing.Rotation());
            if (P.action==Visit::Enter || P.action==Visit::Leave)
                Actor->Pose(P.travel,Slot);
            else
                Actor->PoseStaff(Slot==0 ? UrbanX::Counter::Books : UrbanX::Counter::Cafe,
                    P.action==Visit::Collect ? UrbanX::Service::Ready : UrbanX::Service::Available,Step,Blend);
        }
    }
}
