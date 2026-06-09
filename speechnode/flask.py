"""
Flask integration hook for SpeechNode.

A host app mounts SpeechNode's HTTP surface in one line:

    from speechnode.flask import register_speechnode
    register_speechnode(app)                       # adds /api/speechnode/* routes

Optional hooks let the host customize without forking:

    register_speechnode(
        app,
        url_prefix="/api/speechnode",
        resolve_cwd=lambda req: my_active_project_path(),   # bias vocabulary toward this dir
        aliases={"quad code": "Claude Code"},               # extra term corrections
    )

Endpoints (all under ``url_prefix``):
    GET  /status      -> engine status (deps, phase, progress, ready)
    GET  /syscheck    -> machine suitability (free disk, cpu cores, recommended)
    POST /install     -> start/resume the background install
    POST /transcribe  -> multipart audio -> {ok, text, raw, gap}
"""

from __future__ import annotations

import logging
import os
import re
import tempfile

from flask import Blueprint, jsonify, request

from . import engine, knowledge, postprocess

logger = logging.getLogger("speechnode")


def create_blueprint(url_prefix: str = "/api/speechnode", resolve_cwd=None, aliases=None):
    """Build the SpeechNode Flask blueprint. ``resolve_cwd(request) -> path`` lets the
    host point vocabulary biasing at the active project; ``aliases`` adds term fixes."""
    bp = Blueprint("speechnode", __name__, url_prefix=url_prefix)

    @bp.route("/status", methods=["GET"])
    def status():
        return jsonify(engine.get_status())

    @bp.route("/syscheck", methods=["GET"])
    def syscheck():
        return jsonify(engine.system_check())

    @bp.route("/install", methods=["POST"])
    def install():
        data = request.get_json(silent=True) or {}
        return jsonify(engine.start_install(data.get("model")))

    @bp.route("/transcribe", methods=["POST"])
    def transcribe():
        if "audio" not in request.files:
            return jsonify({"ok": False, "error": "No audio uploaded."}), 400
        f = request.files["audio"]
        cwd = request.form.get("cwd") or None
        if resolve_cwd is not None:
            try:
                cwd = resolve_cwd(request) or cwd
            except Exception:
                pass
        extra_raw = request.form.get("extra") or ""
        extra_terms = [t for t in re.split(r"[,\s]+", extra_raw) if t][:30] or None
        fast = request.form.get("fast") in ("1", "true", "True")

        suffix = os.path.splitext(f.filename or "")[1] or ".webm"
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
        try:
            f.save(tmp.name)
            tmp.close()
            bias = knowledge.build_bias_prompt(cwd=cwd, extra_terms=extra_terms)
            result = engine.transcribe(tmp.name, initial_prompt=bias, fast=fast)
            text = postprocess.clean(result["text"], aliases=aliases)
            return jsonify({"ok": True, "text": text, "raw": result["text"], "gap": result["gap"]})
        except Exception as e:  # noqa: BLE001 — report; the client falls back gracefully
            logger.warning("SpeechNode transcribe failed: %s", e)
            return jsonify({"ok": False, "error": str(e)}), 500
        finally:
            try:
                os.unlink(tmp.name)
            except Exception:
                pass

    return bp


def register_speechnode(app, url_prefix: str = "/api/speechnode", resolve_cwd=None, aliases=None):
    """Register SpeechNode's routes on a Flask ``app``. Returns the app."""
    app.register_blueprint(create_blueprint(url_prefix=url_prefix, resolve_cwd=resolve_cwd, aliases=aliases))
    return app
