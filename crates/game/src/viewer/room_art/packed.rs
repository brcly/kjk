//! Optional fast path for the large, static surface arrays in an offline pack.
//! All scene validation remains in the JSON loader, before any cuts are made.

use super::Section;

/// A compressed block expands to the exact original KJR1 or KJD1 bytes.
/// Validate the declaration before LZ4 allocates. The caller verifies the
/// inner type, content hash and counts as for a loose, uncompressed file.
pub(crate) fn unpack(bytes: Vec<u8>, limit: usize) -> Result<Vec<u8>, String> {
    let Some(block) = bytes.strip_prefix(b"KJZ1") else {
        return Ok(bytes);
    };
    let mut header = block;
    let size = count(&mut header)?;
    if size <= bytes.len() || size > limit || size > block.len().saturating_mul(255) {
        return Err("invalid compressed geometry size".into());
    }
    let raw = lz4_flex::decompress_size_prepended(block).map_err(|e| e.to_string())?;
    if raw.len() != size {
        return Err("incomplete compressed geometry".into());
    }
    Ok(raw)
}

fn take<'a>(data: &mut &'a [u8], bytes: usize) -> Result<&'a [u8], String> {
    let (head, rest) = data.split_at_checked(bytes).ok_or("short room buffer")?;
    *data = rest;
    Ok(head)
}

fn count(data: &mut &[u8]) -> Result<usize, String> {
    let word = take(data, 4)?.first_chunk().ok_or("missing room count")?;
    Ok(u32::from_le_bytes(*word) as usize)
}

fn column<const N: usize>(data: &mut &[u8], len: usize) -> Result<Vec<[f32; N]>, String> {
    let bytes = len.checked_mul(4 * N).ok_or("room column overflow")?;
    let floats = take(data, bytes)?.as_chunks::<4>().0;
    Ok(floats
        .as_chunks::<N>()
        .0
        .iter()
        .map(|v| v.map(f32::from_le_bytes))
        .collect())
}

pub(super) fn decode(mut data: &[u8], expected: Option<blake3::Hash>) -> Result<Section, String> {
    let magic = take(&mut data, 4)?;
    let digest = take(&mut data, 32)?;
    if magic != b"KJR1"
        || expected.is_some_and(|hash| hash.as_bytes() != digest)
        || digest != blake3::hash(data).as_bytes()
    {
        return Err("invalid packed room header or digest".into());
    }
    let size = count(&mut data)?;
    let mut section: Section =
        serde_json::from_slice(take(&mut data, size)?).map_err(|e| e.to_string())?;
    for part in &mut section.surfaces {
        if !part.positions.is_empty()
            || !part.normals.is_empty()
            || !part.uv.is_empty()
            || !part.uv2.is_empty()
            || !part.indices.is_empty()
        {
            return Err("mixed inline and packed room data".into());
        }
        let vertices = count(&mut data)?;
        let indices = count(&mut data)?;
        part.positions = column(&mut data, vertices)?;
        part.normals = column(&mut data, vertices)?;
        part.uv = column(&mut data, vertices)?;
        if part.lightmap.is_some() {
            part.uv2 = column(&mut data, vertices)?;
        }
        part.indices = take(
            &mut data,
            indices.checked_mul(4).ok_or("room index overflow")?,
        )?
        .as_chunks::<4>()
        .0
        .iter()
        .copied()
        .map(u32::from_le_bytes)
        .collect();
    }
    if !data.is_empty() {
        return Err("trailing packed room data".into());
    }
    Ok(section)
}
