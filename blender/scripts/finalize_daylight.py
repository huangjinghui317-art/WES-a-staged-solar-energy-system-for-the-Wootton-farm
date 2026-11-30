from pathlib import Path
import bpy
scenes=sorted(bpy.data.scenes,key=lambda s:s.name)
roof=scenes[0].camera
probe=bpy.data.objects['P2 horizon | 180 deg']
for o in list(bpy.data.objects):
    if o.type=='CAMERA' and o not in (roof,probe):
        assert not o.users_scene
        data=o.data
        bpy.data.objects.remove(o,do_unlink=True)
        if data.users==0:bpy.data.cameras.remove(data)
roof.name='Roof overview';roof.data.name='Roof overview'
guide=bpy.data.texts['WES | Screenshot guide and assumptions']
guide.use_fake_user=True
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
