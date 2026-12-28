// Standalone executable built from an iii worker.
// Compiled with: iii build --target aarch64-apple-darwin
// Produces: .iii/build/standalone-executable-aarch64-apple-darwin.tar.gz
//
// The binary runs standalone (no engine needed for local mode)
// OR connects to an engine when III_URL is set.
//
// use iii_sdk::{register_worker, InitOptions};
//
// #[tokio::main]
// async fn main() {
//     if let Ok(url) = std::env::var("III_URL") {
//         // Engine mode: register as a worker
//         let worker = register_worker(&url, InitOptions::new("standalone")).await.unwrap();
//         worker.register_function("standalone::process", |p| async {
//             Ok(serde_json::json!({"processed": p}))
//         }).await.unwrap();
//         tokio::signal::ctrl_c().await.unwrap();
//     } else {
//         // Standalone mode: run locally, print result
//         println!(r#"{"result": "standalone mode — no engine needed"}"#);
//     }
// }

fn main() {
    match std::env::var("III_URL") {
        Ok(url) => println!("Connecting to engine at {}", url),
        Err(_) => println!("{}", r#"{"mode":"standalone","result":"ok"}"#),
    }
}
