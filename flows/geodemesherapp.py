
# This file is your entry point:
# - add you Python files and folder inside this 'flows' folder
# - add your imports
# - just don't change the name of the function 'run()' nor this filename ('geodemesherapp.py')
#   and everything is gonna be ok.
#
# Remember: everything is gonna be ok in the end: if it's not ok, it's not the end.
# Alternatively, ask for help at https://github.com/deeplime-io/onecode/issues

import onecode

import opengeode as og
import opengeode_geosciences as ogg
import opengeode_io 
import opengeode_geosciencesio as oggio
import opengeode_inspector as inspector
import geode_explicit as explicit
import geode_common as common
import geode_simplex as simplex

import os

def input(path):
  return os.path.join("data/",path) 

def create_folder_if_does_not_exists(path):
  if( not os.path.isdir(path)):
    os.makedirs(path)

def output(path):
  result_path = "data/outputs/geodemesherapp"
  create_folder_if_does_not_exists(result_path)
  return os.path.join(result_path,path)

def create_surface_from_orbital_points(points):
    surface = og.PolygonalSurface3D.create()
    builder = og.PolygonalSurfaceBuilder3D.create(surface)
    vertices=[]
    for point in points:
        vertices.append(builder.create_point(point))
    builder.create_polygon(vertices)
    og.triangulate_surface_mesh3D(surface)
    return og.convert_surface_mesh_into_triangulated_surface3D(surface)

def create_aligned_boxBRep3D(box):
    # corner points on the top of the box. 
    top1 = og.Point3D([box.min().value(0),box.min().value(1),box.max().value(2)])
    top2 = og.Point3D([box.min().value(0),box.max().value(1),box.max().value(2)])
    top3 = og.Point3D([box.max().value(0),box.max().value(1),box.max().value(2)])
    top4 = og.Point3D([box.max().value(0),box.min().value(1),box.max().value(2)])
    # corner points on the bottom of the box. 
    bot1 = og.Point3D([box.min().value(0),box.min().value(1),box.min().value(2)])
    bot2 = og.Point3D([box.min().value(0),box.max().value(1),box.min().value(2)])
    bot3 = og.Point3D([box.max().value(0),box.max().value(1),box.min().value(2)])
    bot4 = og.Point3D([box.max().value(0),box.min().value(1),box.min().value(2)])
    # surface of the bounding box. 
    top = create_surface_from_orbital_points([top1,top2,top3,top4])
    bottom = create_surface_from_orbital_points([bot1,bot2,bot3,bot4])
    front = create_surface_from_orbital_points([top1,top4,bot4,bot1])
    back = create_surface_from_orbital_points([top2,top3,bot3,bot2])
    left = create_surface_from_orbital_points([top1,top2,bot2,bot1])
    right = create_surface_from_orbital_points([top3,top4,bot4,bot3])
    # explicit modeling to create the BRep
    modeler = explicit.BRepExplicitModeler()
    modeler.add_triangulated_surface(top)
    modeler.add_triangulated_surface(bottom)
    modeler.add_triangulated_surface(front)
    modeler.add_triangulated_surface(back)
    modeler.add_triangulated_surface(left)
    modeler.add_triangulated_surface(right)
    return modeler.build()

def create_region_property1d(region, p_name, p_value):
    att_manager = region.mesh().polyhedron_attribute_manager()
    property = att_manager.find_or_create_attribute_variable_int(p_name,p_value )
    for cell_id in range(region.mesh().nb_polyhedra()):
        property.set_value(cell_id,p_value)

def create_surface_property1d(surface, p_name, p_value):
    att_manager = surface.mesh().polygon_attribute_manager()
    property = att_manager.find_or_create_attribute_variable_int(p_name,p_value )
    for pol_id in range(surface.mesh().nb_polygons()):
        property.set_value(pol_id,p_value)

def run():
    onecode.Logger.info(
        """
        #####################################################################
        ###> Hello from GeodeMesherApp!
        ###> Fill in this run() function with something awesome!
        #####################################################################
        """
    )
    
    # User inputs: surface name
    files = [
        "Triangle_mesh_21.ts",
        "Triangle_mesh_23.ts",
        "Triangle_mesh_24.ts",
    ]
    # User inputs: VOI extremities
    min_pt = og.Point3D([1049400, 6874006.57676381, -3000.00000000008])
    max_pt = og.Point3D([1053316.74867152, 6879400, 200.000000000368])

    # load surfaces
    ts_array = [og.load_triangulated_surface3D(input(f)) for f in files]

    # Define VOI
    bbox = og.BoundingBox3D()
    bbox.add_point(min_pt)
    bbox.add_point(max_pt)
    # compute data bbox?
    #for ts in ts_array:
    #    bbox.add_box(ts.bounding_box())

    # compute mesh metric
    metric_ratio = 0.04
    metric = bbox.smallest_length()[1]*metric_ratio

    # create VOI 
    box_brep = create_aligned_boxBRep3D(bbox)

    # explicit modeling to create the BRep
    modeler = explicit.BRepExplicitModeler(box_brep)
    for ts in ts_array:
        modeler.add_triangulated_surface(ts)
    brep = modeler.build()
    #print(inspector.BRepInspector(brep).inspect_brep().string())

    # mesh the BRep
    metric_constraints = simplex.BRepMetricConstraints(brep)
    metric_constraints.set_default_metric(metric)
    brep_meshed = simplex.brep_simplex_remesh(brep,metric_constraints.build_metric())[0]

    # tag surfaces and regions
    value = 1
    for surface in brep_meshed.surfaces():
        create_surface_property1d(surface, "attribute",value)
        value = value+1
    for block in brep_meshed.blocks():
        create_region_property1d(block, "attribute",value)
        value = value+1

    # export meshed brep and attributs
    og.save_brep(brep_meshed,output("amade_brep_meshed_with_attributs.vtm"))
    og.save_brep(brep_meshed,output("amade_brep_meshed_with_attributs.og_brep"))
    og.save_brep(brep_meshed,output("amade_brep_meshed_with_attributs.msh"))
