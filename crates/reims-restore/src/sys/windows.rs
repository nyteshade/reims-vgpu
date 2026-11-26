//! [`super`] on Windows, where reims-ctl makes arm64 VMs under TCG (its host.rs), as on Linux.

use anyhow::{Context, Result};
use std::os::windows::ffi::OsStrExt as _;
use std::path::Path;
use windows_sys::Win32::Storage::FileSystem::GetDiskFreeSpaceExW;

/// The space free to this user on the volume `dir`, which exists, is on.
pub fn free_space(dir: &Path) -> Result<u64> {
    let wide: Vec<u16> = dir.as_os_str().encode_wide().chain(Some(0)).collect();
    let mut free = 0u64;
    // SAFETY: a NUL-terminated path, and one out-pointer the call fills; the others are null.
    let ok = unsafe {
        GetDiskFreeSpaceExW(
            wide.as_ptr(),
            &mut free,
            std::ptr::null_mut(),
            std::ptr::null_mut(),
        )
    };
    if ok == 0 {
        return Err(std::io::Error::last_os_error())
            .with_context(|| format!("GetDiskFreeSpaceExW {}", dir.display()));
    }
    Ok(free)
}

/// The space the file `m` describes takes on its volume, counted as its length: a sparse file's
/// holes count as written, so a check of room for its copy asks for more than the copy takes.
pub fn allocated(m: &std::fs::Metadata) -> u64 {
    m.len()
}

/// Makes the new, empty file `f` sparse (FSCTL_SET_SPARSE), so its length takes no space until it
/// is written. NTFS allocates the whole length that `set_len` gives a file that isn't, and the
/// zero blocks a sparse copy skips then take space too: a restore's 128 GiB disk and its kept
/// copy took 256 GiB of a volume before.
pub fn make_sparse(f: &std::fs::File) -> std::io::Result<()> {
    use std::os::windows::io::AsRawHandle as _;
    use windows_sys::Win32::System::IO::DeviceIoControl;
    use windows_sys::Win32::System::Ioctl::FSCTL_SET_SPARSE;
    let mut returned = 0u32;
    // SAFETY: the handle is f's, open across the call; FSCTL_SET_SPARSE takes no input buffer
    // (which sets the flag) and writes no output, and the call is synchronous (no OVERLAPPED).
    let ok = unsafe {
        DeviceIoControl(
            f.as_raw_handle(),
            FSCTL_SET_SPARSE,
            std::ptr::null(),
            0,
            std::ptr::null_mut(),
            0,
            &mut returned,
            std::ptr::null_mut(),
        )
    };
    if ok == 0 {
        return Err(std::io::Error::last_os_error());
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use std::os::windows::ffi::OsStrExt as _;
    use windows_sys::Win32::Storage::FileSystem::GetCompressedFileSizeW;

    /// The space the file at `p` takes on its volume, its holes left out.
    fn on_disk(p: &std::path::Path) -> u64 {
        let wide: Vec<u16> = p.as_os_str().encode_wide().chain(Some(0)).collect();
        let mut high = 0u32;
        // SAFETY: a NUL-terminated path, and one out-pointer for the size's high half.
        let low = unsafe { GetCompressedFileSizeW(wide.as_ptr(), &mut high) };
        (u64::from(high) << 32) | u64::from(low)
    }

    /// A file made sparse and given a length of 1 GiB takes only the block written into it.
    #[test]
    fn a_sparse_files_length_takes_no_space() {
        use std::os::windows::fs::FileExt as _;
        let p = std::env::temp_dir().join(format!("reims-restore-sparse-{}", std::process::id()));
        let f = std::fs::File::create(&p).unwrap();
        super::make_sparse(&f).unwrap();
        f.set_len(1 << 30).unwrap();
        f.seek_write(&[1u8; 4096], 512 << 20).unwrap();
        drop(f);
        let used = on_disk(&p);
        let _ = std::fs::remove_file(&p);
        assert!(used < 16 << 20, "{used} bytes on disk");
    }
}
