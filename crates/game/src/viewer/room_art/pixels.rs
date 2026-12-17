//! Share immutable room pixels inside each decode job. Keep the TXI,
//! probes and material bindings of each name separate.
use asset_odyssey::texture::TextureIr;
use std::collections::{BTreeMap, BTreeSet};
use std::sync::{Arc, Mutex};

type Chain = Arc<Vec<Vec<u8>>>;
type Key = (u32, u32, u8, [u8; 32]);

pub(crate) fn eligible(names: &BTreeSet<String>, name: &str, tex: &TextureIr) -> bool {
    !names.is_empty()
        && !tex.cube
        && tex.frame_mips.is_empty()
        && names.contains(name.split_once(".kjk_").map_or(name, |(base, _)| base))
}

/// Images already decoded to validate room replacements. Scoped to this
/// load and this resolver. Keep material facts by name, sharing only pixels.
#[derive(Default)]
pub(in crate::viewer) struct Validated {
    pub images: BTreeMap<String, TextureIr>,
    pub pixels: Pixels,
}

#[derive(Default)]
pub(in crate::viewer) struct Pixels(Mutex<BTreeMap<Key, Chain>>);

impl Pixels {
    pub(in crate::viewer) fn share(
        &self,
        names: &BTreeSet<String>,
        name: &str,
        mut tex: TextureIr,
    ) -> TextureIr {
        if eligible(names, name, &tex) {
            // Hash outside the lock. Include mip boundaries even for odd dimensions.
            let mut hash = blake3::Hasher::new();
            for mip in tex.mips.iter() {
                hash.update(&mip.len().to_le_bytes());
                hash.update(mip);
            }
            let key = (
                tex.width,
                tex.height,
                tex.encoding as u8,
                *hash.finalize().as_bytes(),
            );
            let levels = self
                .0
                .lock()
                .unwrap_or_else(std::sync::PoisonError::into_inner)
                .entry(key)
                .or_insert_with(|| tex.mips.clone())
                .clone();
            tex.mips = levels;
        }
        tex
    }
}
