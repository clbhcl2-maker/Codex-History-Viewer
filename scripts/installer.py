"""Per-user Windows Installer package. No custom actions, no startup by default."""
import subprocess, uuid, zipfile
import xml.etree.ElementTree as ET

def build(root,tools,dest,options):
    temp=root.parent
    with zipfile.ZipFile(tools) as z:z.extractall(temp/'wix')
    bin_dir=temp/'wix/tools/bin'
    node=ET.SubElement
    wix=ET.Element('Wix',xmlns='http://schemas.microsoft.com/wix/2006/wi')
    product=node(wix,'Product',Id='*',Name='Codex Lighthouse',Manufacturer='Lighthouse contributors',
                 Version='1.0.0',Language='2052',Codepage='936',UpgradeCode='0774D3FE-A7D0-47BF-940D-BC73F4FFEBB9')
    node(product,'Package',InstallerVersion='500',Compressed='yes',InstallScope='perUser',Platform='x64',
         SummaryCodepage='1252')
    node(product,'MajorUpgrade',DowngradeErrorMessage='A newer version is installed.')
    node(product,'MediaTemplate',EmbedCab='yes',CompressionLevel='high')
    node(product,'Icon',Id='AppIcon.exe',SourceFile=str(root/'Codex Lighthouse.exe'))
    node(product,'Property',Id='ARPPRODUCTICON',Value='AppIcon.exe')
    target=node(product,'Directory',Id='TARGETDIR',Name='SourceDir')
    local=node(target,'Directory',Id='LocalAppDataFolder')
    programs=node(local,'Directory',Id='Programs',Name='Programs')
    node(node(target,'Directory',Id='ProgramMenuFolder'),'Directory',Id='AppMenu',Name='Codex Lighthouse')
    feature=node(product,'Feature',Id='Reader',Title='Codex Lighthouse',Level='1')
    def add(parent,path):
        rel=path.relative_to(root).as_posix()
        guid=uuid.uuid5(uuid.NAMESPACE_URL,'codex-lighthouse/v1/'+rel)
        key='C'+guid.hex
        folder=node(parent,'Directory',Id='INSTALLDIR' if path==root else 'D'+guid.hex,Name=path.name)
        component=node(folder,'Component',Id=key,Guid=str(guid),Win64='yes')
        node(feature,'ComponentRef',Id=key)
        node(component,'RegistryValue',Root='HKCU',Key=r'Software\CodexLighthouse\Components',
             Name=key,Type='integer',Value='1',KeyPath='yes')
        node(component,'RemoveFolder',Id='R'+guid.hex,On='uninstall')
        for index,file in enumerate(sorted(path.iterdir())):
            if file.is_dir():
                add(folder,file)
                continue
            fid='F'+guid.hex+'_'+str(index)
            node(component,'File',Id=fid,Source=str(file))
            if file.name=='Codex Lighthouse.exe':
                for i,(name,arg) in enumerate({'Codex Lighthouse':'',**options}.items()):
                    sc=node(component,'Shortcut',Id='Link'+str(i),Directory='AppMenu',Name=name,
                         Target='[#'+fid+']',WorkingDirectory='INSTALLDIR',Icon='AppIcon.exe',
                         **({'Arguments':arg} if arg else {}))
                    if not arg:
                        node(sc,'ShortcutProperty',Key='System.AppUserModel.ID',Value='CodexLighthouse.Reader.Desktop')
                node(component,'RemoveFolder',Id='RemoveMenu',Directory='AppMenu',On='uninstall')

    add(programs,root)
    ET.ElementTree(wix).write(temp/'setup.wxs',encoding='utf-8',xml_declaration=True)
    subprocess.run([bin_dir/'candle.exe','-nologo','-arch','x64','setup.wxs'],cwd=temp,check=True)
    # ICE uses Windows Installer registration services unavailable on some build hosts.
    subprocess.run([bin_dir/'light.exe','-nologo','-sval','-spdb','-o',dest,'setup.wixobj'],cwd=temp,check=True)

