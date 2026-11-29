"""Film III premium 15-second render: a ray-cast mineral landscape.

The surface is one deterministic 3D height field. The opening impulse leaves
radial geological relief; a later pressure front travels across that same
surface. This renderer is a look-development tool, not the final Blender scene.

Run from films/film3:
    python -m visual.cinematic_render --out output/film3_first_slice_premium.mp4
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess

import cv2
import numpy as np

W, H, FPS, DURATION = 1280, 720, 24, 15.0
FRAMES = int(FPS * DURATION)


def smoothstep(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3.0 - 2.0 * u)


def value_noise(x, z, scale, seed):
    """Deterministic smooth value noise in [-1,1], without periodic tiling."""
    gx, gz = x * scale, z * scale
    ix, iz = np.floor(gx), np.floor(gz)
    fx, fz = gx - ix, gz - iz
    sx = fx * fx * (3.0 - 2.0 * fx)
    sz = fz * fz * (3.0 - 2.0 * fz)

    def h(a, b):
        q = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453123
        return (q - np.floor(q)) * 2.0 - 1.0

    a, b = h(ix, iz), h(ix + 1.0, iz)
    c, d = h(ix, iz + 1.0), h(ix + 1.0, iz + 1.0)
    return ((a * (1.0 - sx) + b * sx) * (1.0 - sz)
            + (c * (1.0 - sx) + d * sx) * sz)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-8)


class Scene:
    def __init__(self, width=W, height=H):
        self.w, self.h = width, height
        self.cx, self.cy = width * 0.5, height * 0.5
        self.fx = width * 0.78
        self.fy = height * 1.18
        self.camera_y = 17.0
        self.pitch = 0.065
        self.cell = 0.38
        self.xmin, self.xmax = -340.0, 340.0
        self.zmax = 430.0
        self.sun = unit(np.array([-0.72, 0.36, -0.59], dtype=np.float32))
        self._build_terrain()
        self._cast_camera()
        self._shade_surface()
        self._build_sky()
        self._build_particles()

    def _build_terrain(self):
        nx = int(round((self.xmax - self.xmin) / self.cell)) + 1
        nz = int(round(self.zmax / self.cell)) + 1
        x = self.xmin + np.arange(nx, dtype=np.float32)[None, :] * self.cell
        z = np.arange(nz, dtype=np.float32)[:, None] * self.cell
        X = np.broadcast_to(x, (nz, nx))
        Z = np.broadcast_to(z, (nz, nx))

        # Large worn basin folds, irregular ridges, fractured plates and grain.
        warp_x = 9.0 * value_noise(X, Z, 0.012, 5) + 3.0 * value_noise(X, Z, 0.033, 8)
        Xw = X + warp_x
        n0 = value_noise(Xw, Z, 0.018, 11)
        n1 = value_noise(Xw, Z, 0.052, 17)
        n2 = value_noise(X, Z, 0.145, 23)
        n3 = value_noise(Xw, Z, 0.39, 31)
        n4 = value_noise(X, Z, 0.95, 41)
        n5 = value_noise(Xw, Z, 1.9, 53)

        centre = 42.0 + 18.0 * np.sin(Z * 0.008 + 0.4) + 9.0 * np.sin(Z * 0.022 + 1.1)
        long_ridge = 9.0 * np.exp(-((X - centre) / 14.0) ** 2)
        parallel_ridge = 5.0 * np.exp(-((X - centre - 25.0) / 10.0) ** 2)
        basin = -4.5 * np.exp(-((X + 48.0) / 55.0) ** 2) + 3.8 * np.exp(-((X - 66.0) / 48.0) ** 2)
        radial = np.sqrt((X * 0.78) ** 2 + (Z - 205.0) ** 2 + 1e-4)
        fossil_rings = 1.9 * np.sin(radial * 0.18 + n0 * 0.45) * np.exp(-radial / 290.0)

        height = (18.0*n0 + 8.0*n1 + 3.7*n2 + 1.25*n3 + 0.42*n4 + 0.12*n5
                  + long_ridge + parallel_ridge + basin + fossil_rings)
        self.hm = cv2.GaussianBlur(height.astype(np.float32), (0, 0), 0.85)
        # World-space normals and curvature are sampled at ray/terrain hits.
        self.grad_z, self.grad_x = np.gradient(self.hm, self.cell, self.cell)
        self.curvature = cv2.Laplacian(self.hm, cv2.CV_32F, ksize=3) / (self.cell*self.cell)
        self.rough_map = (0.58 + 0.22*n3 + 0.12*n4 + 0.08*n5).astype(np.float32)
        self.mineral_map = (0.50 + 0.25*n0 + 0.18*n1 + 0.12*n2).astype(np.float32)
        self.Xmin, self.Zmin = self.xmin, 0.0
        self.nx, self.nz = nx, nz

    def _sample(self, field, x, z):
        gx = np.clip((x - self.xmin) / self.cell, 0, self.nx - 1.001)
        gz = np.clip(z / self.cell, 0, self.nz - 1.001)
        ix, iz = gx.astype(np.int32), gz.astype(np.int32)
        fx, fz = gx - ix, gz - iz
        a = field[iz, ix]
        b = field[iz, ix + 1]
        c = field[iz + 1, ix]
        d = field[iz + 1, ix + 1]
        return ((a*(1-fx)+b*fx)*(1-fz) + (c*(1-fx)+d*fx)*fz).astype(np.float32)

    def _cast_camera(self):
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.xx, self.yy = xx, yy
        self.ray_x = (xx - self.cx) / self.fx
        self.ray_y = (self.cy - yy) / self.fy - self.pitch

        # March forward in camera depth. Each pixel records its first terrain
        # intersection; a few bisection iterations refine the contact point.
        hit = np.zeros((self.h, self.w), dtype=bool)
        low = np.full((self.h, self.w), 1.0, dtype=np.float32)
        high = np.full((self.h, self.w), self.zmax, dtype=np.float32)
        for zstep in np.geomspace(2.0, self.zmax, 76).astype(np.float32):
            active = ~hit
            if not active.any():
                break
            x = self.ray_x * zstep
            y = self.camera_y + self.ray_y * zstep
            terrain = self._sample(self.hm, x, np.full_like(x, zstep))
            crossed = active & (y <= terrain)
            if np.any(crossed):
                high[crossed] = zstep
                hit[crossed] = True
            low[active & ~crossed] = zstep

        # Refine only hit rays.
        for _ in range(6):
            mid = 0.5 * (low + high)
            x = self.ray_x * mid
            y = self.camera_y + self.ray_y * mid
            terrain = self._sample(self.hm, x, mid)
            below = hit & (y <= terrain)
            high[below] = mid[below]
            low[hit & ~below] = mid[hit & ~below]

        self.hit = hit
        self.depth = np.where(hit, 0.5*(low+high), 0.0).astype(np.float32)
        self.wx = (self.ray_x * self.depth).astype(np.float32)
        self.wz = self.depth
        self.wh = self._sample(self.hm, self.wx, np.maximum(self.wz, 0.1))
        self.dx = self._sample(self.grad_x, self.wx, np.maximum(self.wz, 0.1))
        self.dz = self._sample(self.grad_z, self.wx, np.maximum(self.wz, 0.1))
        self.curv = self._sample(self.curvature, self.wx, np.maximum(self.wz, 0.1))
        self.rough = self._sample(self.rough_map, self.wx, np.maximum(self.wz, 0.1))
        self.mineral = self._sample(self.mineral_map, self.wx, np.maximum(self.wz, 0.1))

    def _shade_surface(self):
        normal = unit(np.stack((-self.dx, np.ones_like(self.dx), -self.dz), axis=-1))
        ndotl = np.maximum(np.sum(normal * self.sun, axis=-1), 0.0)

        # Short directional shadow rays give ridges and troughs contact and scale.
        horizontal = np.array([self.sun[0], self.sun[2]], dtype=np.float32)
        horizontal = horizontal / max(float(np.linalg.norm(horizontal)), 1e-6)
        slope = float(self.sun[1] / max(np.linalg.norm(horizontal), 1e-6))
        shadow = np.ones((self.h, self.w), dtype=np.float32)
        for distance in (4.0, 9.0, 17.0, 30.0):
            sx = self.wx + horizontal[0] * distance
            sz = self.wz + horizontal[1] * distance
            sample = self._sample(self.hm, sx, np.maximum(sz, 0.1))
            ray_height = self.wh + slope * distance
            blocked = smoothstep(-1.0, 2.5, sample - ray_height)
            shadow *= 1.0 - 0.19*blocked

        ao = np.clip(0.90 - np.maximum(-self.curv, 0.0)*0.035, 0.55, 1.0)
        diffuse = (0.34 + 0.66*ndotl) * shadow * ao
        albedo_var = np.clip(self.mineral, 0.0, 1.0)
        slope_amt = np.clip(np.sqrt(self.dx*self.dx + self.dz*self.dz)/2.8, 0, 1)
        base = np.stack((0.148 + 0.062*albedo_var + 0.030*slope_amt,
                         0.157 + 0.065*albedo_var + 0.029*slope_amt,
                         0.170 + 0.068*albedo_var + 0.026*slope_amt), axis=-1)
        lit = base * diffuse[..., None]
        warm = np.clip((ndotl - 0.24) / 0.76, 0, 1) ** 1.65
        lit += warm[...,None] * np.array([0.060,0.044,0.025],np.float32) * shadow[...,None]

        # Broad, rough mineral specular rather than glossy wet-rock reflections.
        view = unit(np.stack((-self.ray_x, -self.ray_y, -np.ones_like(self.ray_x)),axis=-1))
        halfv = unit(view + self.sun)
        spec = np.maximum(np.sum(normal*halfv,axis=-1),0)**(10 + 28*(1-self.rough))
        lit += spec[...,None] * np.array([0.052,0.047,0.034],np.float32) * (0.3+0.7*shadow[...,None])

        # Distant atmospheric perspective separates the geological layers.
        fog = np.clip(np.maximum((self.depth - 45.0)/290.0,0.0)**1.25,0,0.78)
        haze = np.array([0.105,0.127,0.145],np.float32)
        lit = lit*(1-fog[...,None]) + haze*fog[...,None]
        lit[~self.hit] = 0
        self.surface = lit.astype(np.float32)

    def _build_sky(self):
        y = self.yy / self.h
        x = self.xx / self.w
        top = np.array([0.006,0.011,0.021],np.float32)
        middle = np.array([0.018,0.030,0.047],np.float32)
        horizon = np.array([0.095,0.118,0.137],np.float32)
        a = smoothstep(0.0,0.68,y)[...,None]
        b = smoothstep(0.60,0.92,y)[...,None]
        sky = top*(1-a)+middle*a
        sky = sky*(1-b)+horizon*b
        low_glow = np.exp(-((y-0.405)/0.105)**2)*np.exp(-((x-0.55)/0.5)**2)
        sky += low_glow[...,None]*np.array([0.028,0.026,0.020],np.float32)
        cloud = (np.sin(x*21+y*13)+0.45*np.sin(x*43-y*29+0.8)+0.2*np.sin(x*87+y*63))
        cloud = np.clip(cloud-0.65,0,1)*np.clip((y-0.12)*2.1,0,1)
        sky *= 1-cloud[...,None]*0.11
        self.sky = sky.astype(np.float32)

    def _build_particles(self):
        rng = np.random.default_rng(2411)
        n = 260
        self.pz = rng.uniform(18,240,n).astype(np.float32)
        self.px = rng.uniform(-180,180,n).astype(np.float32)
        self.py = rng.uniform(0.05,2.2,n).astype(np.float32)
        self.ps = rng.uniform(0.3,1.5,n).astype(np.float32)
        self.phase = rng.uniform(0,2*np.pi,n).astype(np.float32)

    def _particle_pass(self, frame, t, front_x=None):
        drift = 0.28*t
        x = self.px + drift + 0.8*np.sin(self.phase+t*0.35)
        z = self.pz
        y = self.py + 0.12*np.sin(self.phase*1.7+t*0.7)
        sx = (self.cx + self.fx*x/z).astype(np.int32)
        sy = (self.cy - self.fy*((y-self.camera_y)/z + self.pitch)).astype(np.int32)
        valid = (sx>=0)&(sx<self.w)&(sy>=0)&(sy<self.h)&(sy>self.cy-45)
        if front_x is not None:
            particle_screen_x = self.cx + self.fx*x/z
            valid &= np.abs(particle_screen_x-front_x) < (12.0 + z*0.10)
        ids=np.where(valid)[0]
        ids=ids[np.argsort(z[ids])[::-1]]
        for i in ids:
            size=max(1,min(3,int(2.7/math.sqrt(float(z[i]))*float(self.ps[i]))))
            alpha=float(np.clip(0.06+0.12*(1-z[i]/280),0.035,0.13))
            if front_x is not None:
                alpha*=1.8
            c=int(95+120*alpha)
            cv2.circle(frame,(int(sx[i]),int(sy[i])),size,(c,int(c*0.94),int(c*0.83)),-1,cv2.LINE_AA)

    def _source_pixel(self, x=0.0, z=230.0, y=18.5):
        sx=int(self.cx+self.fx*x/z)
        sy=int(self.cy-self.fy*((y-self.camera_y)/z+self.pitch))
        return sx,sy

    def render(self,t):
        t=float(t)
        image=self.sky.copy()
        image[self.hit]=self.surface[self.hit]
        front_x=None

        if t<7.0:
            radius=2.0+t*30.0
            r=np.sqrt((self.wx)**2+(self.wz-230.0)**2+1e-5)
            d=r-radius
            width=2.6+0.11*radius
            crest=np.exp(-0.5*(d/width)**2)*self.hit
            trailing=np.sin(np.maximum(radius-r,0)*0.31)*np.exp(-np.maximum(radius-r,0)/28.0)
            trailing*= (r<radius)*self.hit
            reveal=float(smoothstep(0.15,6.6,t))
            wave=(0.22+0.78*reveal)
            image[self.hit] *= (0.025+0.975*reveal)
            ringlight=(0.28*crest+0.12*np.clip(trailing,0,1))*wave
            image += ringlight[...,None]*np.array([0.34,0.27,0.17],np.float32)
            # The passing contour changes the shading of the same 3D surface.
            image -= (0.20*crest)[...,None]*np.array([0.08,0.09,0.10],np.float32)
        elif t<=13.75:
            progress=float(np.clip((t-7.0)/6.5,0,1))
            front_x=-75.0+progress*(self.w+150.0)
            front_slope=(front_x-self.cx)/self.fx
            d=self.wx-front_slope*self.wz
            width=np.maximum(8.0*self.wz/self.fx,1e-3)
            crest=np.exp(-0.5*(d/width)**2)*self.hit
            wake=np.exp(-0.5*((d+3.0*width)/(width*1.7))**2)*self.hit
            shoulders=np.exp(-0.5*((d-2.5*width)/(width*2.4))**2)*self.hit
            # A lifted pressure ridge and its lee-side shadow make the signal
            # appear to pass through terrain, not sweep across the screen.
            image += (0.78*crest+0.24*wake)[...,None]*np.array([0.34,0.27,0.17],np.float32)
            image -= (0.34*shoulders)[...,None]*np.array([0.095,0.102,0.11],np.float32)
            # A restrained line of airborne grit is emitted at the front.
            moving_dust=np.exp(-0.5*(d/width)**2)*np.clip((self.wz-20)/80,0,1)*self.hit
            image += moving_dust[...,None]*np.array([0.020,0.016,0.010],np.float32)
        else:
            image[self.hit]=self.surface[self.hit]

        # A little shaft of grazing atmosphere, emerging with the landscape.
        beam=np.exp(-((self.xx-self.w*0.57-(self.cy-self.yy)*0.08)/155.0)**2)
        beam*=np.exp(-((self.yy-self.cy+30)/250.0)**2)*smoothstep(2.0,7.0,t)
        image+=beam[...,None]*np.array([0.012,0.010,0.006],np.float32)

        # Soft display transform. Keep deep shadow detail while retaining filmic blacks.
        frame=np.clip(np.power(np.clip(image,0,1),0.82)*255.0,0,255).astype(np.uint8)
        if t<7.0:
            pt=self._source_pixel()
            strength=float(1.0-smoothstep(1.0,6.7,t))
            if strength>0.001:
                glow=np.zeros_like(frame)
                cv2.circle(glow,pt,2,(220,205,165),-1,cv2.LINE_AA)
                glow=cv2.GaussianBlur(glow,(0,0),8)
                frame=cv2.addWeighted(frame,1.0,glow,0.62*strength,0)
                cv2.circle(frame,pt,1,(235,222,190),-1,cv2.LINE_AA)
        self._particle_pass(frame,t,front_x)

        # restrained highlight bloom, subtle grain and vignette
        lum=cv2.cvtColor(frame,cv2.COLOR_RGB2GRAY).astype(np.float32)
        mask=np.clip((lum-110)/115,0,1)
        bloom=cv2.GaussianBlur((frame.astype(np.float32)*mask[...,None]).astype(np.uint8),(0,0),8.5)
        frame=cv2.addWeighted(frame,1.0,bloom,0.20,0)
        xn=(self.xx-self.cx)/self.cx; yn=(self.yy-self.cy)/self.cy
        vig=np.clip(1.0-0.18*(xn*xn+yn*yn),0.65,1.0)
        frame=np.clip(frame.astype(np.float32)*vig[...,None],0,255).astype(np.uint8)
        rng=np.random.default_rng(30000+int(t*FPS))
        frame=np.clip(frame.astype(np.float32)+rng.normal(0,0.65,(self.h,self.w,1)),0,255).astype(np.uint8)

        # Contract to the initial source point.
        if t>13.75:
            u=float(smoothstep(13.75,15.0,t))
            point=self._source_pixel()
            rad=(1-u)*max(self.w,self.h)*0.82+3
            dist=np.sqrt((self.xx-point[0])**2+(self.yy-point[1])**2)
            aperture=1.0-smoothstep(rad-30,rad+30,dist)
            frame=np.clip(frame.astype(np.float32)*aperture[...,None],0,255).astype(np.uint8)
            glow=np.zeros_like(frame)
            cv2.circle(glow,point,2,(220,205,168),-1,cv2.LINE_AA)
            glow=cv2.GaussianBlur(glow,(0,0),8)
            frame=cv2.addWeighted(frame,1.0,glow,0.55*u,0)
        return frame


def render_video(output,width=W,height=H,fps=FPS,duration=DURATION,start_frame=0,frame_count=None):
    output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
    ffmpeg=shutil.which("ffmpeg")
    if not ffmpeg: raise RuntimeError("ffmpeg is required")
    scene=Scene(width,height)
    total=int(round(fps*duration))
    start_frame=int(start_frame)
    count=total-start_frame if frame_count is None else int(frame_count)
    if start_frame<0 or count<1 or start_frame+count>total:
        raise ValueError("requested frame range is outside the programme")
    cmd=[ffmpeg,"-hide_banner","-loglevel","error","-y",
         "-f","rawvideo","-pix_fmt","rgb24","-s",f"{width}x{height}","-r",str(fps),"-i","-",
         "-frames:v",str(count),"-an","-c:v","libx264","-preset","slow","-crf","15",
         "-pix_fmt","yuv420p","-profile:v","high","-movflags","+faststart",
         "-metadata","title=The World That Listens — Film III visual proof",
         "-metadata","comment=Procedural 3D heightfield look-development render; not final master",
         str(output)]
    process=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        for local_i in range(count):
            i=start_frame+local_i
            frame=scene.render(i/fps)
            process.stdin.write(frame.tobytes())
            if local_i%24==0: print(f"Rendered frames {i:03d}/{start_frame+count-1:03d}",flush=True)
        process.stdin.close()
        code=process.wait()
        if code: raise subprocess.CalledProcessError(code,cmd)
    except Exception:
        if process.stdin and not process.stdin.closed: process.stdin.close()
        process.kill()
        raise
    manifest = {
        "title": "The World That Listens — Film III",
        "render": "first 15-second 3D height-field look-development preview",
        "status": "visual_proof_not_final_master",
        "file": output.name,
        "duration_seconds": count / float(fps),
        "programme_duration_seconds": float(duration),
        "start_frame": start_frame,
        "frame_count": count,
        "frame_rate": fps,
        "resolution": [width, height],
        "codec": "H.264 High Profile, yuv420p",
        "method": "CPU ray-cast procedural height field with terrain-space disturbance and pressure-front lighting",
        "audio": "delivered separately as 8-channel PCM24 WAV; not muxed to avoid unverified channel-layout metadata",
        "limitations": [
            "look-development render, not the final 150-second edit",
            "not yet a Blender production scene or HDR master",
            "reference room profile remains unapproved for live playback until channel identification is repeated"
        ]
    }
    output.with_suffix(output.suffix + ".json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {output}: frames {start_frame}-{start_frame+count-1}, {width}x{height}",flush=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out",default="output/film3_first_slice_premium.mp4")
    p.add_argument("--width",type=int,default=W); p.add_argument("--height",type=int,default=H)
    p.add_argument("--fps",type=int,default=FPS); p.add_argument("--duration",type=float,default=DURATION)
    p.add_argument("--start-frame",type=int,default=0); p.add_argument("--frame-count",type=int,default=None)
    a=p.parse_args(); render_video(a.out,a.width,a.height,a.fps,a.duration,a.start_frame,a.frame_count)

if __name__=="__main__": main()
