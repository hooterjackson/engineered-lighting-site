"""Read installed KiCad STEP models as millimetre meshes using Open CASCADE."""

from pathlib import Path


def step_meshes(model_path: Path) -> list[dict]:
    """Tessellate the assembly by face colour, preserving its local CAD transform.

    Coordinates are STEP millimetres in each model's native reference frame.
    Colour channels are scene-linear RGBA, as provided by OCCT.
    """
    from OCP.BRep import BRep_Tool
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_ExtendedString
    from OCP.TDF import TDF_LabelSequence
    from OCP.TDocStd import TDocStd_Document
    from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
    from OCP.TopLoc import TopLoc_Location
    from OCP.TopoDS import TopoDS, TopoDS_Iterator
    from OCP.XCAFDoc import XCAFDoc_DocumentTool
    from OCP.XCAFPrs import XCAFPrs, XCAFPrs_IndexedDataMapOfShapeStyle

    doc = TDocStd_Document(TCollection_ExtendedString("XmlXCAF"))
    reader = STEPCAFControl_Reader()
    reader.SetColorMode(True)
    reader.SetSHUOMode(True)
    if reader.ReadFile(str(model_path)) != IFSelect_RetDone or not reader.Transfer(doc):
        raise ValueError(f"Could not read STEP geometry from {model_path.name}")
    shapes = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    roots = TDF_LabelSequence()
    shapes.GetFreeShapes(roots)
    meshes = {}

    def rgba(color):
        rgb = color.GetRGB()
        return tuple(round(channel, 6) for channel in (rgb.Red(), rgb.Green(), rgb.Blue(), color.Alpha()))

    def add_face(shape, color):
        face = TopoDS.Face_s(shape)
        location = TopLoc_Location()
        surface = BRep_Tool.Triangulation_s(face, location)
        if not surface or not surface.NbTriangles():
            return
        mesh = meshes.setdefault(color, {"vertices": [], "faces": [], "color": list(color[:3]), "alpha": color[3]})
        vertices, triangles = mesh["vertices"], mesh["faces"]
        transform = location.Transformation()
        base = len(vertices) - 1  # OCCT indices are 1-based.
        reversed_order = (face.Orientation() == TopAbs_REVERSED) != transform.IsNegative()
        vertices.extend([round(axis, 6) for axis in surface.Node(i).Transformed(transform).Coord()]
                        for i in range(1, surface.NbNodes() + 1))
        for i in range(1, surface.NbTriangles() + 1):
            a, b, c = surface.Triangle(i).Get()
            if reversed_order:
                b, c = c, b
            triangles.append([a + base, b + base, c + base])

    def walk(shape, color, styles):
        if styles.Contains(shape):
            style = styles.FindFromKey(shape)
            if not style.IsVisible():
                return
            if style.IsSetColorSurf():
                color = rgba(style.GetColorSurfRGBA())
            else:
                material = style.Material()
                if material and not material.IsEmpty():
                    color = rgba(material.BaseColor())
        if shape.ShapeType() == TopAbs_FACE:
            add_face(shape, color)
            return
        children = TopoDS_Iterator(shape)
        while children.More():
            walk(children.Value(), color, styles)
            children.Next()

    for i in range(1, roots.Length() + 1):
        label = roots.Value(i)
        shape = shapes.GetShape_s(label)
        styles = XCAFPrs_IndexedDataMapOfShapeStyle()
        XCAFPrs.CollectStyleSettings_s(label, TopLoc_Location(), styles)
        BRepMesh_IncrementalMesh(shape, 0.012, False, 0.24)
        walk(shape, (0.23, 0.23, 0.23, 1.0), styles)

    if not meshes:
        raise ValueError(f"STEP model contains no visible triangles: {model_path.name}")
    return list(meshes.values())
