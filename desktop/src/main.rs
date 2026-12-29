// LiftPlan for Windows: the live web app in its own window. The app itself stays in ../index.html.
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::{webview::NewWindowResponse, Manager, Url, WebviewUrl, WebviewWindowBuilder};
use tauri_plugin_opener::OpenerExt;
use tauri_plugin_window_state::StateFlags;

/// LiftPlan's own pages stay in the app. The scale page needs Bluetooth, which only a full browser has.
fn stays_inside(url: &Url) -> bool {
    match url.scheme() {
        "about" | "blob" | "data" | "tauri" => true,
        "http" | "https" => match url.host_str() {
            Some("tauri.localhost") => true,
            Some("gabecarv.github.io") => {
                let path = url.path();
                (path == "/liftplan" || path.starts_with("/liftplan/"))
                    && !path.ends_with("/weigh-in.html")
                    && !path.ends_with(".shortcut")
            }
            _ => false,
        },
        _ => false,
    }
}

/// Only web, mail and calendar links are handed to Windows.
fn open_outside(app: &tauri::AppHandle, url: &Url) {
    if matches!(url.scheme(), "http" | "https" | "mailto" | "webcal") {
        let _ = app.opener().open_url(url.as_str(), None::<&str>);
    }
}

fn main() {
    tauri::Builder::default()
        // Opening LiftPlan twice brings the first window forward, so two copies never save over each other.
        .plugin(tauri_plugin_single_instance::init(|app, _, _| {
            if let Some(w) = app.get_webview_window("main") {
                let _ = w.unminimize();
                let _ = w.set_focus();
            }
        }))
        .plugin(tauri_plugin_opener::Builder::new().open_js_links_on_click(false).build())
        .plugin(
            tauri_plugin_window_state::Builder::default()
                .with_state_flags(StateFlags::SIZE | StateFlags::POSITION | StateFlags::MAXIMIZED)
                .build(),
        )
        .setup(|app| {
            // Start smaller on a small screen, so nothing sits behind the taskbar.
            let (mut wide, mut tall) = (1280.0_f64, 820.0_f64);
            if let Some(m) = app.primary_monitor()? {
                let room = m.work_area().size.to_logical::<f64>(m.scale_factor());
                wide = wide.min(room.width - 24.0);
                tall = tall.min(room.height - 56.0); // the title bar comes on top
            }
            let (nav, new) = (app.handle().clone(), app.handle().clone());
            let window = WebviewWindowBuilder::new(app, "main", WebviewUrl::App("index.html".into()))
                .title("LiftPlan")
                .inner_size(wide, tall)
                .min_inner_size(400.0, 560.0)
                .center()
                .zoom_hotkeys_enabled(true)
                .on_navigation(move |url| {
                    let inside = stays_inside(url);
                    if !inside {
                        open_outside(&nav, url);
                    }
                    inside
                })
                .on_new_window(move |url, _| {
                    if stays_inside(&url) {
                        return NewWindowResponse::Allow;
                    }
                    open_outside(&new, &url);
                    NewWindowResponse::Deny
                });
            #[cfg(windows)]
            let window = window.scroll_bar_style(tauri::webview::ScrollBarStyle::FluentOverlay);
            window.build()?;
            Ok(())
        })
        .run(tauri::generate_context!())
        .expect("LiftPlan could not start");
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn links_go_to_the_right_place() {
        for (url, inside) in [
            ("https://gabecarv.github.io/liftplan/", true),
            ("https://gabecarv.github.io/liftplan/coach.html#split", true),
            ("http://tauri.localhost/index.html", true),
            ("https://gabecarv.github.io/liftplan/weigh-in.html", false),
            ("https://gabecarv.github.io/liftplan/LiftPlan%20Daily.shortcut", false),
            ("https://gabecarv.github.io/liftplan-other/", false),
            ("https://gabecarv.github.io.example.com/liftplan/", false),
            ("https://www.google.com/maps", false),
            ("webcal://liftplan-calendar.gabecarv.workers.dev/x.ics", false),
            ("file:///C:/Windows", false),
        ] {
            assert_eq!(stays_inside(&Url::parse(url).unwrap()), inside, "{url}");
        }
    }
}
