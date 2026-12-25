"""Isaac Sim 5.1 in NVIDIA's container: start without a window, render a picture of a cube, save it as /out/render.png."""

from isaacsim import SimulationApp

app = SimulationApp({"headless": True, "width": 640, "height": 480, "enable_cameras": True})
print("MARK app started", flush=True)

import numpy as np
import omni.replicator.core as rep
import omni.usd
from PIL import Image
from pxr import UsdGeom, UsdLux

stage = omni.usd.get_context().get_stage()
UsdLux.DistantLight.Define(stage, "/World/sun").CreateIntensityAttr(3000)
cube = UsdGeom.Cube.Define(stage, "/World/cube")
cube.CreateSizeAttr(1.0)
cube.CreateDisplayColorAttr([(0.8, 0.2, 0.1)])
camera = rep.create.camera(position=(4, 4, 3), look_at=(0, 0, 0))
rgb = rep.AnnotatorRegistry.get_annotator("rgb")
rgb.attach(rep.create.render_product(camera, (640, 480)))
for _ in range(20):
    rep.orchestrator.step()
image = np.asarray(rgb.get_data())[..., :3].astype("uint8")
print("MARK image", image.shape, "mean", float(image.mean()), "std", float(image.std()), flush=True)
Image.fromarray(image).save("/out/render.png")
app.close()
