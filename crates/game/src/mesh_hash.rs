//! The lighting caches have distinct, stable wire formats. Feed Blake3
//! whole blocks so it can hash several chunks in parallel, with bounded
//! scratch space and the same little-endian bytes on every host.

use blake3::Hasher;

pub fn indices(h: &mut Hasher, values: &[u32]) {
    h.update(&(values.len() as u64).to_le_bytes());
    let mut buffer = [[0; 4]; 4096];
    for chunk in values.chunks(buffer.len()) {
        for (out, &value) in buffer.iter_mut().zip(chunk) {
            *out = value.to_le_bytes();
        }
        h.update(buffer[..chunk.len()].as_flattened());
    }
}

/// Both keys prefix a column with the row count. Only the fitted light
/// grid also prefixes each row with the number of components.
pub fn column<const N: usize>(h: &mut Hasher, rows: &[[f32; N]], row_lengths: bool) {
    h.update(&(rows.len() as u64).to_le_bytes());
    let mut buffer = [0; 16 * 1024];
    let prefix = if row_lengths { 8 } else { 0 };
    let stride = prefix + 4 * N;
    for chunk in rows.chunks(buffer.len() / stride) {
        let bytes = &mut buffer[..chunk.len() * stride];
        for (out, row) in bytes.chunks_exact_mut(stride).zip(chunk) {
            if row_lengths {
                out[..8].copy_from_slice(&(N as u64).to_le_bytes());
            }
            for (dst, value) in out[prefix..].as_chunks_mut::<4>().0.iter_mut().zip(row) {
                *dst = value.to_le_bytes();
            }
        }
        h.update(bytes);
    }
}
