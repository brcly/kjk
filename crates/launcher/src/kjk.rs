//! `kjk`: runs its library (`crates/kjk`) with the rendering systems in
//! crates of their own, which only the programs depend on.

fn main() -> std::process::ExitCode {
    let stamp = kjk::BuildStamp {
        version: env!("KJK_VERSION"),
        git_sha: env!("KJK_GIT_SHA"),
    };
    let code = kjk::run(stamp, &[game_grass::SYSTEM, game_effects::SYSTEM, game_water::SYSTEM, game_impostors::SYSTEM, game_fires::SYSTEM, game_sky::SYSTEM, game_distance::SYSTEM, game_blown_sand::SYSTEM, game_small_life::SYSTEM, game_heat::SYSTEM, game_eyes::SYSTEM, game_crowns::SYSTEM]);
    #[cfg(all(target_os = "linux", target_env = "gnu"))]
    skip_library_cleanup();
    code
}

/// Ends the process without the cleanup that libraries do at exit.
///
/// NVIDIA's driver compiles shaders again on a thread of its own after the
/// game has started. The game cannot wait for that thread. When the process
/// exits, a handler of the driver frees the state that the thread still uses.
/// The game crashed that way, with a segmentation fault, when it was closed a
/// few seconds after it started.
///
/// The game has already saved and closed everything at this point. The system
/// runs the handler that was registered last first, and this one ends the
/// process, so the handlers of the libraries never run. The exit code stays.
#[cfg(all(target_os = "linux", target_env = "gnu"))]
fn skip_library_cleanup() {
    use std::ffi::{c_int, c_void};
    use std::io::Write as _;

    unsafe extern "C" {
        fn on_exit(handler: extern "C" fn(c_int, *mut c_void), argument: *mut c_void) -> c_int;
        fn _exit(code: c_int) -> !;
    }
    extern "C" fn leave(code: c_int, _: *mut c_void) {
        let _ = std::io::stdout().flush();
        let _ = std::io::stderr().flush();
        // SAFETY: `_exit` only ends the process.
        unsafe { _exit(code) }
    }
    // SAFETY: `leave` has the signature that `on_exit` asks for and never
    // reads its argument.
    unsafe { on_exit(leave, std::ptr::null_mut()) };
}
