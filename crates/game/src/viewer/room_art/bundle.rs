//! Mount an optional indexed art pack for this area's renderer alone.
//! No changes to the install, profile, simulation resolver or other areas.

use std::collections::BTreeMap;
use std::path::{Path, PathBuf};
use std::sync::Arc;

use fmt_odyssey::ResType;
use serde::Deserialize;
use vfs::resolver::{Layer, Location, Rank, Resolver};

use super::finishes::Finishes;

#[derive(Deserialize)]
struct Index {
    version: u32,
    modules: BTreeMap<String, Area>,
}

#[derive(Deserialize)]
struct Area {
    rooms: BTreeMap<String, String>,
    textures: BTreeMap<String, String>,
    #[serde(default)]
    finishes: BTreeMap<String, Finishes>,
}

pub(in crate::viewer) struct Library {
    root: PathBuf,
    rooms: Option<BTreeMap<String, blake3::Hash>>,
    pub(in crate::viewer) finishes: BTreeMap<String, Finishes>,
    pub(in crate::viewer) textures: Option<Resolver>,
}

pub(in crate::viewer) struct Manifest {
    pub(super) path: PathBuf,
    pub(super) digest: Option<blake3::Hash>,
}

fn resource(name: &str) -> bool {
    (1..=16).contains(&name.len())
        && name
            .bytes()
            .all(|b| b.is_ascii_lowercase() || b.is_ascii_digit() || b == b'_')
}

fn digest(key: &str) -> Result<blake3::Hash, String> {
    blake3::Hash::from_hex(key).map_err(|_| "invalid content key in room pack".to_owned())
}

impl Library {
    pub(in crate::viewer) fn open(
        root: PathBuf,
        module: &str,
        resolver: &Resolver,
    ) -> Result<Option<Self>, String> {
        let index = root.join("pack.json");
        if !index.is_file() {
            return Ok(Some(Self {
                root,
                rooms: None,
                finishes: BTreeMap::new(),
                textures: None,
            }));
        }
        let data = std::fs::read(index).map_err(|e| e.to_string())?;
        let mut index: Index = serde_json::from_slice(&data).map_err(|e| e.to_string())?;
        if index.version != 1 || !resource(module) {
            return Err("unsupported room pack or module".into());
        }
        let Some(area) = index.modules.remove(module) else {
            return Ok(None);
        };
        let mut rooms = BTreeMap::new();
        for (model, key) in area.rooms {
            if !resource(&model) {
                return Err(format!("invalid room name {model}"));
            }
            rooms.insert(model, digest(&key)?);
        }
        // Material-only variants can follow an animated mesh. Keep them private
        // to this pack, with no access to arbitrary names in the game resolver.
        for (room, bindings) in &area.finishes {
            if !resource(room)
                || bindings.names().any(|(from, to)| {
                    !resource(from)
                        || !resource(to)
                        || !["tga", "tpc"]
                            .iter()
                            .any(|ext| area.textures.contains_key(&format!("{to}.{ext}")))
                })
            {
                return Err(format!("invalid material bindings in {room}"));
            }
        }
        let textures = mount(&root, resolver, area.textures)?;
        Ok(Some(Self {
            root: root.join("rooms"),
            rooms: Some(rooms),
            finishes: area.finishes,
            textures: Some(textures),
        }))
    }

    pub(in crate::viewer) fn manifest(&self, module: &str, model: &str) -> Option<Manifest> {
        match &self.rooms {
            Some(rooms) => Some(Manifest {
                digest: Some(*rooms.get(model)?),
                path: self.root.join(module).join(format!("{model}.kjroom")),
            }),
            None => super::manifest(&self.root, module, model)
                .map(|path| Manifest { path, digest: None }),
        }
    }
}

fn mount(
    root: &Path,
    resolver: &Resolver,
    files: BTreeMap<String, String>,
) -> Result<Resolver, String> {
    let mut resources = BTreeMap::new();
    let mut pixels = BTreeMap::<String, Arc<[u8]>>::new();
    for (name, key) in files {
        let (stem, extension) = name.rsplit_once('.').ok_or("invalid room resource")?;
        let kind = match extension {
            "tga" => ResType::TGA,
            "tpc" => ResType::TPC,
            "txi" => ResType::TXI,
            _ => return Err(format!("unexpected room resource {name}")),
        };
        if !resource(stem) {
            return Err(format!("invalid room texture name {stem}"));
        }
        // TPC can shadow TGA. A pre-existing TXI can change either.
        for ty in [ResType::TPC, ResType::TGA, ResType::TXI] {
            if let Some(found) = resolver.find(stem, ty) {
                return Err(format!(
                    "texture {stem} conflicts with {}",
                    found.layer.name
                ));
            }
        }
        // Check the content once per module and share immutable bytes even
        // when different rooms bind different TXIs to the same image.
        let bytes = match pixels.get(&key) {
            Some(bytes) => Arc::clone(bytes),
            None => {
                let expected = digest(&key)?;
                let data = std::fs::read(root.join("textures").join(&key))
                    .map_err(|e| format!("reading {name} ({key}): {e}"))?;
                if blake3::hash(&data) != expected {
                    return Err(format!("invalid digest for {name} ({key})"));
                }
                Arc::clone(pixels.entry(key).or_insert_with(|| data.into()))
            }
        };
        let size = bytes.len() as u64;
        resources.insert(
            (stem.to_owned(), kind),
            Location::held_span(name.into(), bytes, 0, size),
        );
    }
    Ok(resolver.with_layer(Layer {
        name: "room textures".into(),
        rank: Rank::Directory,
        resources,
        hidden: Default::default(),
    }))
}
