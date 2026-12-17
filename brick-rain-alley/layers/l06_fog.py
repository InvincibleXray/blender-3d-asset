"""Stage 6. Bounded night mist with separate practical-light scattering."""
import bmesh
import bpy
from mathutils import Vector
from config import CFG
from layers import l01_model


def _mist(collection):
    material = bpy.data.materials.new("M06_AlleyMist")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    out = tree.nodes.new("ShaderNodeOutputMaterial")
    fog = tree.nodes.new("ShaderNodeVolumePrincipled")
    fog.location = (-350, 0)
    fog.inputs["Color"].default_value = (.83, .83, .89, 1)
    sigma = 3.912 / CFG.fog_visibility_m
    fog.inputs["Density"].default_value = sigma
    fog.inputs["Anisotropy"].default_value = CFG.fog_anisotropy
    # Low background radiance for unresolved city light beyond the set.
    fog.inputs["Emission Color"].default_value = (.82, .73, .83, 1)
    fog.inputs["Emission Strength"].default_value = CFG.fog_ambient * sigma
    tree.links.new(fog.outputs["Volume"], out.inputs["Volume"])

    # Extend beyond the floor and rear building so no volume boundary is visible.
    lo = Vector((-6.2, CFG.alley_start_y - .32, -.51))
    hi = Vector((6.2, CFG.rear_bldg_y + 1.35, CFG.left_wall_height + .75))
    mesh = bmesh.new()
    l01_model._add_box_mat(mesh, (lo + hi) * .5, hi - lo, mat_idx=0)
    obj = l01_model._finalize_bmesh("M06_MistEnvelope", mesh, [material], collection)
    obj.display_type = "WIRE"
    return obj


def setup():
    collection = l01_model.ensure_collection("06_Fog")
    mist = _mist(collection)
    receivers = bpy.data.collections.new("06_MistOnly")
    receivers.objects.link(mist)
    # Keep the linked surface fills from illuminating the entire air column.
    for obj in bpy.context.scene.objects:
        if obj.type == "LIGHT":
            obj.data.volume_factor = .0 if obj.name.startswith("L05_") else .035

    # The surrounding set supplies the occlusion. Restrict surface-only fixtures
    # to the same meshes they lit before mist was added.
    surfaces = bpy.data.collections.new("06_Surfaces")
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj != mist:
            surfaces.objects.link(obj)
    for obj in bpy.context.scene.objects:
        if obj.type == "LIGHT" and obj.light_linking.receiver_collection is None:
            obj.light_linking.receiver_collection = surfaces

    def scatter(name, center, radius, color, watts):
        data = bpy.data.lights.new(name, "POINT")
        data.energy, data.color = watts, color
        data.shadow_soft_size = radius
        obj = bpy.data.objects.new(name, data)
        obj.location = center
        obj.visible_glossy = False
        obj.light_linking.receiver_collection = receivers
        collection.objects.link(obj)

    lamp = bpy.data.objects["L05_Gooseneck"].location
    room = bpy.data.objects["L05_BlueWindow"].location
    scatter("L06_AmberScatter", lamp + Vector((.04, -.03, -.05)),
            .34, (1, .61, .32), CFG.fog_lamp_w)
    scatter("L06_BlueScatter", room + Vector((-.43, 0, .36)),
            .48, (.11, .36, 1), CFG.fog_window_w)
    # Offset extinction on the reflected path at the drain and at the bin lid.
    bpy.data.objects["L05_AmberReturn"].data.energy = CFG.road_bounce_w * 1.65
    bpy.data.objects["L05_BinReturn"].data.energy *= 1.65
    bpy.context.scene.cycles.volume_bounces = 0
