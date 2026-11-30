"""Render replaceable report previews without altering the saved farm scene."""
import bpy
from pathlib import Path
import sys
from mathutils import Vector

s=bpy.context.scene
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s.render.resolution_percentage=100; s.cycles.samples=26
s.render.resolution_x,s.render.resolution_y=1440,810
for camera,file in [('01 Site overview','site-overview.png'),('02 Array and inverter','pv-detail.png'),('03 Service yard','service-yard.png')]:
    s.camera=bpy.data.objects[camera];s.render.filepath=str(out/file);bpy.ops.render.render(write_still=True)
data=bpy.data.cameras.new('Cover study');data.lens=38;data.sensor_width=36
cam=bpy.data.objects.new('Cover study',data);s.collection.objects.link(cam)
cam.location=(-8.3,38.0,25.0);cam.rotation_euler=(Vector((14.0,11.8,1.15))-cam.location).to_track_quat('-Z','Y').to_euler();s.camera=cam
s.render.resolution_x,s.render.resolution_y=1440,1230
s.render.filepath=str(out/'farm-cover.png');bpy.ops.render.render(write_still=True)
