"""Standalone UE editor command. Run against a clean generated audio directory."""
from pathlib import Path
import unreal as ue

ROOT = '/Game/UrbanX/Audio'
SOURCE = Path(__file__).resolve().parents[3]/'sound/Pneumatic.wav'


def checked(result, operation):
    if isinstance(result,tuple):
        *items,status=result
    else:
        status,items=result,[]
    if status != ue.MetaSoundBuilderResult.SUCCEEDED:
        raise RuntimeError(operation+' failed')
    return items[0] if len(items)==1 else items


def build():
    library = ue.EditorAssetLibrary
    if not SOURCE.is_file() or any(library.does_asset_exist(ROOT+'/'+name)
                                   for name in ('Pneumatic','MS_Pneumatic','SM_UrbanFoley')):
        raise RuntimeError('Source missing or audio assets already exist')
    tools = ue.AssetToolsHelpers.get_asset_tools()
    task = ue.AssetImportTask()
    for k,v in dict(automated=True,filename=str(SOURCE),destination_path=ROOT,save=True).items():
        task.set_editor_property(k,v)
    tools.import_asset_tasks([task])
    wave = library.load_asset(ROOT+'/Pneumatic')
    if not wave:
        raise RuntimeError('WAV import failed')
    submix = tools.create_asset('SM_UrbanFoley',ROOT,ue.SoundSubmix,ue.SoundSubmixFactory())
    if not submix or not library.save_loaded_asset(submix,False):
        raise RuntimeError('Foley submix failed')
    system = ue.get_engine_subsystem(ue.MetaSoundBuilderSubsystem)
    editor = ue.get_editor_subsystem(ue.MetaSoundEditorSubsystem)
    builder,play,finished,outputs = checked(system.create_source_builder(
        'UrbanPneumatic',ue.MetaSoundOutputAudioFormat.MONO,True),'source')
    name = ue.MetasoundFrontendClassName(namespace='UE',name='Wave Player',variant='Mono')
    node = checked(builder.add_node_by_class_name(name),'wave player')

    def pin(label):
        return checked(builder.find_node_input_by_name(node,label),label)

    def output(label):
        return checked(builder.find_node_output_by_name(node,label),label)

    checked(builder.set_node_input_default(pin('Wave Asset'),system.create_object_meta_sound_literal(wave)),'wave')
    checked(builder.connect_nodes(play,pin('Play')),'play')
    checked(builder.connect_nodes(output('Out Mono'),outputs[0]),'audio')
    checked(builder.connect_nodes(output('On Finished'),finished),'end')
    checked(editor.build_to_asset(builder,'URBANX','MS_Pneumatic',ROOT),'publish')
    asset = library.load_asset(ROOT+'/MS_Pneumatic')
    asset.set_editor_property('sound_submix_object',submix)
    if not library.save_loaded_asset(asset,False):
        raise RuntimeError('MetaSound save failed')
    ue.log('URBANX pneumatic source saved')


build()
