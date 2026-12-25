#!/usr/bin/env python3
"""Atur tata letak dua monitor tanpa paket xorg-xrandr (lewat XRandR/xcffib).

Monitor DVI dijadikan utama (primary) di kiri (0,0), monitor HDMI kedua di
sebelah kanannya. Idempoten: kalau posisi/primary sudah benar, tidak melakukan
apa-apa. Dipanggil dari config.py saat Qtile start/reload dan bisa dijalankan
manual: python3 ~/.config/qtile/display_setup.py [--status]
"""

import sys

import xcffib
import xcffib.randr as randr


def _name(info):
    raw = bytes(info.name) if info.name else b""
    return raw.decode(errors="replace")


def _collect(ext, root):
    res = ext.GetScreenResources(root).reply()
    outputs = []
    for out in res.outputs:
        info = ext.GetOutputInfo(out, res.config_timestamp).reply()
        if info.connection != randr.Connection.Connected or not info.crtc:
            continue
        crtc = ext.GetCrtcInfo(info.crtc, res.config_timestamp).reply()
        outputs.append(
            {
                "id": out,
                "name": _name(info),
                "crtc": info.crtc,
                "x": crtc.x,
                "y": crtc.y,
                "width": crtc.width,
                "height": crtc.height,
                "mode": crtc.mode,
                "rotation": crtc.rotation,
                "crtc_outputs": list(crtc.outputs),
            }
        )
    primary = ext.GetOutputPrimary(root).reply().output
    return res, outputs, primary


def _set_pos(ext, res, out, x, y):
    ext.SetCrtcConfig(
        out["crtc"],
        0,  # CurrentTime
        res.config_timestamp,
        x,
        y,
        out["mode"],
        out["rotation"],
        len(out["crtc_outputs"]),
        out["crtc_outputs"],
    ).reply()


def _overlap(ax, aw, bx, bw):
    return ax < bx + bw and bx < ax + aw


def ensure_layout(verbose=False):
    """Pastikan DVI primary di kiri dan HDMI secondary di kanan."""
    try:
        conn = xcffib.connect()
    except Exception as exc:  # mis. DISPLAY belum siap
        if verbose:
            print(f"display_setup: tidak bisa konek X: {exc}")
        return False

    try:
        setup = conn.get_setup()
        root = setup.roots[conn.pref_screen].root
        ext = conn(randr.key)
        try:
            ext.QueryVersion(randr.MAJOR_VERSION, randr.MINOR_VERSION).reply()
        except Exception as exc:
            if verbose:
                print(f"display_setup: RandR tidak tersedia: {exc}")
            return False

        res, outputs, primary = _collect(ext, root)

        dvi = next((o for o in outputs if "DVI" in o["name"].upper()), None)
        hdmi = next(
            (o for o in outputs if "HDMI" in o["name"].upper() and o is not dvi), None
        )
        if dvi is None or hdmi is None:
            if verbose:
                print(
                    "display_setup: butuh monitor DVI dan HDMI; terdeteksi:",
                    [(o["name"], o["x"], o["y"], o["width"], o["height"]) for o in outputs],
                )
            return False

        if verbose:
            print("sebelum:", [(o["name"], o["x"], o["y"], o["width"], o["height"]) for o in outputs],
                  "primary:", primary)

        target = {dvi["id"]: (0, 0), hdmi["id"]: (dvi["width"], 0)}
        need_move = any((o["x"], o["y"]) != target[o["id"]] for o in (dvi, hdmi))
        need_primary = primary != dvi["id"]

        if need_move:
            # Pindahkan dulu monitor yang akan bergeser supaya tidak tumpang
            # tindih dengan posisi lama monitor satunya.
            dvi_xy = target[dvi["id"]]
            hdmi_xy = target[hdmi["id"]]

            if _overlap(dvi_xy[0], dvi["width"], hdmi["x"], hdmi["width"]) or _overlap(
                hdmi_xy[0], hdmi["width"], dvi["x"], dvi["width"]
            ):
                far_x = max(
                    dvi["x"] + dvi["width"],
                    hdmi["x"] + hdmi["width"],
                    dvi_xy[0] + dvi["width"],
                    hdmi_xy[0] + hdmi["width"],
                )
                _set_pos(ext, res, hdmi, far_x, 0)
                hdmi["x"] = far_x

            if (dvi["x"], dvi["y"]) != dvi_xy:
                _set_pos(ext, res, dvi, *dvi_xy)
            if (hdmi["x"], hdmi["y"]) != hdmi_xy:
                _set_pos(ext, res, hdmi, *hdmi_xy)

        if need_primary:
            ext.SetOutputPrimary(root, dvi["id"])
        conn.flush()

        if verbose:
            res2, outputs2, primary2 = _collect(ext, root)
            print("sesudah:", [(o["name"], o["x"], o["y"], o["width"], o["height"]) for o in outputs2],
                  "primary:", next((o["name"] for o in outputs2 if o["id"] == primary2), primary2))
        return bool(need_move or need_primary)
    finally:
        try:
            conn.disconnect()
        except Exception:
            pass


if __name__ == "__main__":
    ensure_layout(verbose=True)
