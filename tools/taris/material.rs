//! Procedural, tileable K1 surface data. Units below are UV coordinates scaled
//! to a 1024-unit square. No colour pixels, game files or external art needed.
use std::{
    fs::File,
    io::{self, BufWriter, Write},
    path::Path,
};

const N: usize = 1024;
#[derive(Clone, Copy)]
struct Surface {
    height: f32,
    rough: f32,
    metal: f32,
    cavity: f32,
}

fn fade(t: f32) -> f32 {
    let x = t.clamp(0., 1.);
    x * x * (3. - 2. * x)
}
fn mix(a: f32, b: f32, t: f32) -> f32 {
    a + (b - a) * t
}
fn hash(a: i32, b: i32) -> f32 {
    let mut s = (a as u32).wrapping_mul(0x45d9f3b) ^ (b as u32).wrapping_mul(0x119de1f3) ^ 0x1c9d5;
    s = (s ^ (s >> 16)).wrapping_mul(0x7feb352d);
    s = (s ^ (s >> 15)).wrapping_mul(0x846ca68b);
    ((s ^ (s >> 16)) >> 8) as f32 / 8388608. - 1.
}
fn noise(x: f32, y: f32, w: i32, h: i32) -> f32 {
    let (u, v) = (x * w as f32 / 1024., y * h as f32 / 1024.);
    let (i, j) = (u.floor() as i32, v.floor() as i32);
    let f = |a: i32, b: i32| hash((i + a).rem_euclid(w), (j + b).rem_euclid(h));
    let t = fade(u.fract());
    mix(
        mix(f(0, 0), f(1, 0), t),
        mix(f(0, 1), f(1, 1), t),
        fade(v.fract()),
    )
}
fn dist(x: f32, p: f32) -> f32 {
    ((x + p * 0.5).rem_euclid(p) - p * 0.5).abs()
}
fn line(d: f32, r: f32) -> f32 {
    1. - fade((d.abs() - r * 0.26) / (r * 0.74))
}
fn panel(x: f32, y: f32, w: f32, h: f32, cut: f32) -> f32 {
    let (u, v) = (x.abs() - w, y.abs() - h);
    u.max(v)
        .max((u + v + cut) * std::f32::consts::FRAC_1_SQRT_2)
}
impl Surface {
    fn new(h: f32, r: f32, m: f32) -> Self {
        Self {
            height: h,
            rough: r,
            metal: m,
            cavity: 1.,
        }
    }
    fn groove(&mut self, d: f32, r: f32, depth: f32) {
        let profile = line(d, r);
        let rim = line(d.abs() - r * 0.9, 1.45);
        self.height += depth * (rim * 0.07 - profile);
        self.rough = mix(self.rough, 0.82, profile);
        self.metal = mix(self.metal, 0.05, profile);
        self.cavity = self.cavity.min(1. - 0.52 * profile);
    }
    fn trim(&mut self, d: f32, width: f32) {
        let band = fade((width - d.abs()) / 2.);
        self.metal = mix(self.metal, 0.82, band);
        self.rough = mix(self.rough, 0.285, band);
        self.height += band * 0.56;
    }
}
fn field(name: &str, x: f32, y: f32) -> Surface {
    let (u, v) = ((x - 512.).abs(), (y - 512.).abs());
    let grain = hash(x as i32, y as i32);
    let fine = noise(x, y, 230, 230);
    let wear = noise(x, y, 7, 7) * 0.62 + noise(x, y, 21, 21) * 0.25 + noise(x, y, 66, 66) * 0.13;
    let brush = noise(x, y, 11, 480);
    let mut s = match name {
        "floor01" => {
            // The two inset covers have a shared double seal at the centre.
            let mut f = Surface::new(0., 0.435, 0.025);
            let end = 512. - v;
            let side = if x < 512. { x - 101. } else { 909. - x };
            let diagonal = if x < 512. { x - end } else { 1024. - x - end };
            let channel = if end < 102. { diagonal * 0.707 } else { side };
            f.groove(channel, 6., 1.85);
            f.trim(channel + 1., 3.5);
            // The central seam finishes at different X positions on each side.
            let span = (x - 549.).abs() - 348.;
            f.groove((v - 21.).abs().max(span), 6.6, 1.78);
            f.groove((x - 204.).abs().max(v - 321.), 5.8, 1.47);
            f.groove((v - 463.).abs().max((x - 540.).abs() - 350.), 6., 1.28);
            f.trim((v - 463.).abs().max((x - 540.).abs() - 346.), 3.2);
            f.groove(512. - u.max(v), 4., 1.2);
            let screw = (u - 378.).hypot(v - 380.);
            f.groove(screw - 5.3, 2., 0.82);
            if screw < 4.5 {
                f.metal = 0.72;
                f.rough = 0.29;
            }
            f.height += fine * 0.082 + grain * 0.033;
            f.rough += 0.095 * wear + 0.04 * fine;
            f
        }
        "pwall01" => {
            let mut f = Surface::new(0., 0.36, 0.36);
            // Modular brushed alloy, with a recessed service strip.
            let d = panel(u, v, 496., 488., 53.);
            f.groove(d, 4.5, 1.9);
            f.trim(d + 8., 2.2);
            f.groove(panel(u, v - 437., 359., 22., 14.), 3.4, 1.4);
            let pin = (u - 436.).hypot(v - 411.);
            f.groove(pin - 7., 2.4, 1.25);
            if pin < 5. {
                f.trim(0., 5.);
            }
            f.height += brush * 0.056;
            f
        }
        "pwall03" => {
            let mut f = Surface::new(0., 0.43, 0.21);
            let z = (y + 1.).rem_euclid(1024. / 3.);
            let rail = dist(z, 1024. / 3.);
            f.groove(rail, 5.5, 2.0);
            f.trim(rail - 8., 3.5);
            f.groove(z - 181., 4.5, 1.8);
            f.trim(z - 167., 10.);
            if z < 180. {
                f.trim(x - 515., 6.);
                f.groove((x - 515.).abs() - 9., 3.3, 1.3);
            } else {
                for rib in [142., 265., 413., 662., 771., 906.] {
                    f.trim(x - rib, 4.8);
                    f.groove((x - rib).abs() - 7.5, 2.9, 1.32);
                }
            }
            f
        }
        "pwall04" => {
            let mut f = Surface::new(0., 0.395, 0.24);
            let seg = 1024. / 3.;
            let half = dist(x - seg * 0.5, seg);
            let contour = if y < 392. {
                171. - 0.35 * y
            } else if y < 555. {
                34. + (y - 392.) * 0.24
            } else {
                74.
            };
            if y < 561. {
                f.groove(half - contour, 4.8, 2.2);
                f.trim(half - contour + 8., 2.3);
            }
            if half < 35. {
                f.groove(y - 392., 4., 1.9);
            }
            if half > 73. {
                f.groove(y - 555., 4., 1.9);
            }
            f.groove(half - seg * 0.5, 3.6, 1.4);
            f
        }
        "bwall06" => {
            let mut f = Surface::new(0., 0.43, 0.18);
            f.groove(u - (484. - y).max(104.), 5.8, 2.6);
            if u < 104. {
                f.groove(y - 383., 5., 2.1);
            }
            if u > 124. && (398.0..882.0).contains(&y) {
                let d = dist(u - 191., 127.);
                f.groove(d - 23., 4., 1.5);
                f.trim(d - 16., 4.);
                f.height -= 1.7 * line(d, 21.);
            }
            f
        }
        "bwall09" => {
            let mut f = Surface::new(0., 0.56, 0.12);
            f.groove(panel(u, v, 494., 492., 24.), 3.8, 1.4);
            f.rough += 0.18 * fade((v - 370.) / 142.);
            f.height += fine * 0.2;
            f
        }
        // Retain the existing shared bump texture on these surfaces.
        "nwall04" => {
            let mut f = Surface::new(0., 0.46 + 0.095 * wear, 0.03);
            let joint = panel(u, v, 502., 502., 40.);
            f.groove(joint, 3.5, 0.);
            f.trim(joint + 8., 1.7);
            f
        }
        "bwall04" => {
            let mut f = Surface::new(0., 0.43 + 0.12 * wear, 0.16);
            let frame = panel(u, v, 503., 496., 55.);
            f.groove(frame, 4.1, 0.);
            f.trim(frame + 7., 2.6);
            let cap = (u - 435.).hypot(v - 440.);
            f.groove(cap - 6.5, 2.8, 0.);
            if cap < 5. {
                f.metal = 0.62;
                f.rough = 0.29;
            }
            f
        }
        _ => unreachable!(),
    };
    s.height += 0.035 * grain + 0.045 * fine;
    s.rough =
        (s.rough + 0.07 * wear + 0.028 * fine + 0.014 * grain + 0.018 * brush).clamp(0.18, 0.94);
    s
}

// RGB8 TPC with a full mip chain. Normal vectors are averaged in
// tangent space and normalised again at each level. Row zero is bottom.
fn write_map(path: &Path, mut data: Vec<[f32; 3]>, normal: bool) -> io::Result<()> {
    let mut dst = BufWriter::new(File::create_new(path)?);
    let mut header = [0u8; 128];
    header[8..10].copy_from_slice(&(N as u16).to_le_bytes());
    header[10..12].copy_from_slice(&(N as u16).to_le_bytes());
    header[12] = 2;
    header[13] = N.ilog2() as u8 + 1;
    dst.write_all(&header)?;
    let mut n = N;
    loop {
        for c in &mut data {
            if normal {
                let mag = c.iter().map(|v| v * v).sum::<f32>().sqrt();
                for a in c.iter_mut() {
                    *a /= mag;
                }
            }
            let rgb = c.map(|t| {
                assert!(t.is_finite());
                let val = if normal { t * 0.5 + 0.5 } else { t };
                (val.clamp(0., 1.) * 255.).round() as u8
            });
            dst.write_all(&rgb)?;
        }
        if n == 1 {
            break;
        }
        let mut next = Vec::with_capacity(n * n / 4);
        for j in (0..n).step_by(2) {
            for i in (0..n).step_by(2) {
                let k = j * n + i;
                next.push(std::array::from_fn(|a| {
                    (data[k][a] + data[k + 1][a] + data[k + n][a] + data[k + n + 1][a]) * 0.25
                }));
            }
        }
        data = next;
        n /= 2;
    }
    dst.flush()
}
fn main() -> io::Result<()> {
    let root = std::env::args().nth(1).unwrap();
    let root = Path::new(&root);
    std::fs::create_dir_all(root)?;
    for name in [
        "pwall01", "pwall03", "pwall04", "floor01", "bwall06", "bwall09", "bwall04", "nwall04",
    ] {
        let pixels: Vec<_> = (0..N * N)
            .map(|i| field(name, (i % N) as f32 + 0.5, (N - i / N) as f32 - 0.5))
            .collect();
        let rgb = pixels
            .iter()
            .map(|c| [c.rough, c.metal, c.cavity])
            .collect();
        write_map(&root.join(format!("lts_{name}_rm.tpc")), rgb, false)?;
        if !matches!(name, "bwall04" | "nwall04") {
            let mut normals = Vec::with_capacity(N * N);
            let h = |x: usize, y: usize| pixels[(y % N) * N + x % N].height;
            for y in 0..N {
                for x in 0..N {
                    let dx = (h(x + 1, y) - h(x + N - 1, y)) * 0.5;
                    let dy = (h(x, y + 1) - h(x, y + N - 1)) * 0.5;
                    normals.push([-dx, -dy, 1.]);
                }
            }
            write_map(&root.join(format!("lts_{name}_n.tpc")), normals, true)?;
        }
    }
    Ok(())
}
