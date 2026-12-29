import base64
import hashlib
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_PATH = os.path.join(ROOT, "data", "recipes.json")
CONFIG_PATH = os.path.join(ROOT, "data", "site-config.json")
OUT_PATH = os.path.join(ROOT, "docs", "index.html")
MANIFEST_PATH = os.path.join(ROOT, "docs", "manifest.webmanifest")

DEFAULT_SITE_CONFIG = {
    "title": "Carnet de Recettes de Myriam",
    "short_title": "Recettes Myriam",
    "subtitle": "",
    "welcome_tip": "Touchez une recette pour cocher les ingrédients, voir la photo manuscrite ou la compléter en discutant.",
    "search_placeholder": "Rechercher une recette, un ingrédient (chocolat, citron, thermomix)…",
    "theme": "terracotta",
    "font_scale": "normal",
    "heading_style": "serif",
    "colors": {
        "bg": "#FAF6F0",
        "surface": "#FFFFFF",
        "surface_soft": "#F3ECE2",
        "ink": "#2A211B",
        "ink_muted": "#6E6055",
        "border": "#E5DACB",
        "accent": "#B8533A",
        "accent_soft": "#F8E8E3",
    },
    "custom_css": "",
    "assistant_name": "Assistant du Carnet",
    # Adresse du service séparé « liste-courses ». Vide : fonction masquée.
    "courses_url": "",
}

HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="fr" data-font-scale="normal" data-heading-style="serif">
<head>
  <meta charset="UTF-8" />
  <meta http-equiv="Content-Security-Policy" content="__CSP__" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <meta name="theme-color" content="__THEME_ACCENT__" id="metaThemeColor" />
  <meta name="apple-mobile-web-app-capable" content="yes" />
  <meta name="apple-mobile-web-app-status-bar-style" content="default" />
  <meta name="apple-mobile-web-app-title" content="__SHORT_TITLE__" />
  <link rel="manifest" href="manifest.webmanifest" />
  <link rel="icon" type="image/svg+xml" href="icons/icon.svg" />
  <link rel="apple-touch-icon" href="icons/apple-touch-icon.png" />
  <title>__PAGE_TITLE__</title>
  <style>
    :root {
      --bg: #FAF6F0;
      --surface: #FFFFFF;
      --surface-soft: #F3ECE2;
      --ink: #2A211B;
      --ink-muted: #6E6055;
      --border: #E5DACB;
      --accent: #B8533A;
      --accent-soft: #F8E8E3;
      --ok-bg: #E6F2EA;
      --ok-ink: #24633B;
      --warn-bg: #FDF1DF;
      --warn-ink: #8C510E;
      --err-bg: #FCE7E6;
      --err-ink: #9E2B26;
      --radius: 14px;
      --shadow: 0 3px 12px rgba(42, 33, 27, 0.06);
      --shadow-lg: 0 18px 44px rgba(42, 33, 27, 0.18);
      --font-heading: Georgia, "Palatino Linotype", "Book Antiqua", Palatino, serif;
      --font-body: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    }

    html {
      font-size: 16px;
      caret-color: var(--accent);
    }

    html[data-font-scale="large"] { font-size: 17.5px; }
    html[data-font-scale="xlarge"] { font-size: 19px; }
    html[data-heading-style="sans"] {
      --font-heading: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    }

    ::selection {
      background: var(--accent-soft);
      color: var(--ink);
    }

    * { box-sizing: border-box; }

    *::-webkit-scrollbar { width: 10px; height: 10px; }
    *::-webkit-scrollbar-track { background: var(--bg); }
    *::-webkit-scrollbar-thumb {
      background: var(--border);
      border-radius: 999px;
      border: 2px solid var(--bg);
    }
    *::-webkit-scrollbar-thumb:hover { background: var(--ink-muted); }

    :focus-visible {
      outline: 2px solid var(--accent);
      outline-offset: 2px;
    }

    body {
      margin: 0;
      font-family: var(--font-body);
      background: var(--bg);
      color: var(--ink);
      line-height: 1.55;
      -webkit-font-smoothing: antialiased;
      font-variant-numeric: tabular-nums;
    }

    header {
      background: linear-gradient(180deg, var(--surface-soft) 0%, var(--bg) 100%);
      border-bottom: 1px solid var(--border);
      padding: 26px 20px 20px;
    }

    .container {
      max-width: 1180px;
      margin: 0 auto;
    }

    .brand-row {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      margin-bottom: 18px;
    }

    .brand-titles {
      display: flex;
      flex-direction: column;
      gap: 4px;
    }

    h1 {
      margin: 0;
      font-family: var(--font-heading);
      font-size: clamp(1.65rem, 3vw, 2.25rem);
      font-weight: 700;
      color: var(--ink);
      letter-spacing: -0.01em;
      text-wrap: balance;
    }

    .subtitle {
      color: var(--ink-muted);
      font-size: 0.94rem;
    }

    .header-actions {
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 8px;
    }

    .btn-primary {
      border: 1px solid var(--accent);
      background: var(--accent);
      color: #FFFFFF;
      padding: 9px 15px;
      border-radius: 999px;
      font-size: 0.9rem;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 8px;
      box-shadow: 0 4px 14px rgba(42, 33, 27, 0.12);
      transition: transform 0.15s ease, filter 0.15s ease;
    }

    .btn-primary:hover {
      filter: brightness(0.95);
      transform: translateY(-1px);
    }

    .btn-secondary-pill {
      border: 1.5px solid var(--accent);
      background: var(--surface);
      color: var(--ink);
      padding: 8.5px 15px;
      border-radius: 999px;
      font-size: 0.9rem;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 7px;
      box-shadow: var(--shadow);
      transition: transform 0.15s ease, background-color 0.15s ease;
    }

    .btn-secondary-pill:hover {
      background: var(--accent-soft);
      transform: translateY(-1px);
    }

    .btn-secondary-pill svg {
      width: 17px;
      height: 17px;
      color: var(--accent);
      flex-shrink: 0;
    }

    .btn-primary svg, .btn svg {
      width: 17px;
      height: 17px;
      flex-shrink: 0;
    }

    .search-bar {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      align-items: center;
    }

    .search-input-wrap {
      position: relative;
      flex: 1 1 300px;
    }

    .search-input-wrap svg {
      position: absolute;
      left: 14px;
      top: 50%;
      transform: translateY(-50%);
      width: 18px;
      height: 18px;
      color: var(--ink-muted);
      pointer-events: none;
    }

    #searchInput {
      width: 100%;
      padding: 12px 80px 12px 42px;
      border: 1.5px solid var(--border);
      border-radius: 999px;
      background: var(--surface);
      font-size: 1rem;
      color: var(--ink);
      outline: none;
      transition: border-color 0.15s, box-shadow 0.15s;
    }

    #searchInput::placeholder {
      color: var(--ink-muted);
      opacity: 0.85;
    }

    #searchInput:focus {
      border-color: var(--accent);
      box-shadow: 0 0 0 3px var(--accent-soft);
    }

    #clearSearch {
      position: absolute;
      right: 46px;
      top: 50%;
      transform: translateY(-50%);
      border: none;
      background: transparent;
      color: var(--ink-muted);
      font-size: 1.2rem;
      cursor: pointer;
      padding: 4px 8px;
      display: none;
    }

    .search-input-wrap .search-voice-btn {
      position: absolute;
      right: 6px;
      top: 50%;
      transform: translateY(-50%);
      width: 34px;
      height: 34px;
      border-radius: 50% !important;
      border: 1px solid var(--border) !important;
      background: var(--surface-soft) !important;
      color: var(--accent) !important;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 0 !important;
      cursor: pointer;
      transition: background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease;
    }

    .search-input-wrap .search-voice-btn:hover,
    .search-input-wrap .search-voice-btn.active {
      background: var(--accent) !important;
      border-color: var(--accent) !important;
      color: #FFFFFF !important;
    }

    .search-input-wrap .search-voice-btn svg {
      position: static;
      left: auto;
      top: auto;
      transform: none;
      width: 17px;
      height: 17px;
      color: currentColor;
      pointer-events: none;
    }

    select.filter-select {
      padding: 11px 14px;
      border: 1.5px solid var(--border);
      border-radius: 999px;
      background: var(--surface);
      color: var(--ink);
      font-size: 0.92rem;
      cursor: pointer;
      outline: none;
    }

    select.filter-select:focus {
      border-color: var(--accent);
    }

    .pills {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-top: 16px;
    }

    .pill {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      padding: 6px 13px;
      border-radius: 999px;
      font-size: 0.86rem;
      cursor: pointer;
      transition: background-color 0.15s, border-color 0.15s, color 0.15s;
      display: inline-flex;
      align-items: center;
      gap: 6px;
    }

    .pill:hover {
      border-color: var(--accent);
    }

    .pill.active {
      background: var(--accent);
      color: #FFFFFF;
      border-color: var(--accent);
    }

    .pill .cnt {
      font-size: 0.78rem;
      opacity: 0.84;
    }

    main {
      padding: 24px 20px 96px;
    }

    .results-meta {
      scroll-margin-top: 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 16px;
      font-size: 0.9rem;
      color: var(--ink-muted);
    }

    .grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
      gap: 18px;
    }

    .card {
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px;
      box-shadow: var(--shadow);
      cursor: pointer;
      display: flex;
      flex-direction: column;
      gap: 10px;
      transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease;
    }

    .card:hover {
      transform: translateY(-2px);
      box-shadow: 0 8px 22px rgba(42, 33, 27, 0.1);
      border-color: var(--accent);
    }

    .card-top {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 8px;
    }

    .cat-label {
      font-size: 0.76rem;
      font-weight: 600;
      color: var(--accent);
      letter-spacing: 0.02em;
    }

    .badge {
      font-size: 0.74rem;
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 999px;
      white-space: nowrap;
    }

    .badge.complete { background: var(--ok-bg); color: var(--ok-ink); }
    .badge.a_verifier { background: var(--warn-bg); color: var(--warn-ink); }
    .badge.incomplete { background: var(--err-bg); color: var(--err-ink); }

    .card h2 {
      margin: 0;
      font-family: var(--font-heading);
      font-size: 1.2rem;
      line-height: 1.3;
      color: var(--ink);
      text-wrap: balance;
    }

    .card-meta {
      display: flex;
      flex-wrap: wrap;
      gap: 8px 14px;
      font-size: 0.84rem;
      color: var(--ink-muted);
    }

    .card-preview {
      font-size: 0.88rem;
      color: var(--ink-muted);
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
      margin: 0;
    }

    .card-footer {
      margin-top: auto;
      padding-top: 10px;
      border-top: 1px dashed var(--border);
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 0.8rem;
      color: var(--ink-muted);
    }

    .appliance-tag {
      background: var(--surface-soft);
      color: var(--ink);
      padding: 2px 8px;
      border-radius: 6px;
      font-weight: 500;
    }

    .empty-state {
      text-align: center;
      padding: 60px 20px;
      color: var(--ink-muted);
    }

    /* Modal / Recipe Detail */
    .modal-backdrop {
      position: fixed;
      inset: 0;
      background: rgba(31, 24, 19, 0.6);
      display: none;
      justify-content: center;
      align-items: flex-start;
      overflow-y: auto;
      padding: 24px 14px 90px;
      z-index: 1000;
    }

    .modal-backdrop.open {
      display: flex;
    }

    .modal {
      background: var(--surface);
      border-radius: 18px;
      max-width: 1080px;
      width: 100%;
      box-shadow: var(--shadow-lg);
      overflow: hidden;
      margin: auto 0;
    }

    .modal-header {
      background: var(--bg);
      border-bottom: 1px solid var(--border);
      padding: 20px 24px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 16px;
      flex-wrap: wrap;
    }

    .modal-header h2 {
      margin: 6px 0 0;
      font-family: var(--font-heading);
      font-size: clamp(1.35rem, 2.5vw, 1.85rem);
      line-height: 1.25;
      text-wrap: balance;
    }

    .modal-actions {
      display: flex;
      gap: 8px;
      align-items: center;
      flex-shrink: 0;
      flex-wrap: wrap;
    }

    .btn {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      padding: 8px 13px;
      border-radius: 10px;
      font-size: 0.88rem;
      font-weight: 500;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 6px;
      transition: background-color 0.15s, border-color 0.15s;
    }

    .btn:hover {
      background: var(--surface-soft);
      border-color: var(--accent);
    }

    .btn-accent-soft {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--ink);
      font-weight: 600;
    }

    .btn-close {
      font-size: 1.25rem;
      line-height: 1;
      padding: 7px 12px;
    }

    .modal-body {
      display: grid;
      grid-template-columns: 1.25fr 0.95fr;
      gap: 28px;
      padding: 24px;
    }

    .modal-body.single-col {
      grid-template-columns: 1fr;
      max-width: 74ch;
    }

    @media (max-width: 860px) {
      .modal-body {
        grid-template-columns: 1fr;
        padding: 18px;
      }
      .modal-header {
        padding: 16px 18px;
      }
    }

    .meta-strip {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-bottom: 20px;
    }

    .meta-chip {
      background: var(--surface-soft);
      padding: 6px 12px;
      border-radius: 10px;
      font-size: 0.86rem;
    }

    .meta-chip strong {
      color: var(--ink);
      margin-right: 4px;
    }

    .issues-box {
      background: var(--warn-bg);
      border: 1px solid #EBC690;
      color: #5E3608;
      border-radius: 12px;
      padding: 14px 16px;
      margin-bottom: 22px;
      font-size: 0.92rem;
    }

    .issues-box.incomplete {
      background: var(--err-bg);
      border-color: #ECAFA9;
      color: #6E1A16;
    }

    .issues-box h3 {
      margin: 0 0 8px;
      font-size: 0.96rem;
    }

    .issues-box ul {
      margin: 0 0 12px;
      padding-left: 18px;
    }

    .section-title {
      font-family: var(--font-heading);
      font-size: 1.15rem;
      margin: 22px 0 10px;
      padding-bottom: 6px;
      border-bottom: 1px solid var(--border);
      color: var(--ink);
    }

    .section-title:first-child {
      margin-top: 0;
    }

    .ingredients-list {
      list-style: none;
      padding: 0;
      margin: 0 0 24px;
      max-width: 68ch;
    }

    .ingredients-list li {
      padding: 7px 0;
      border-bottom: 1px dotted var(--border);
      display: flex;
      align-items: flex-start;
      gap: 10px;
      font-size: 0.98rem;
    }

    .ingredients-list li.subhead {
      font-weight: 700;
      color: var(--accent);
      border-bottom: none;
      padding-top: 14px;
    }

    .ingredients-list input[type="checkbox"] {
      margin-top: 4px;
      accent-color: var(--accent);
      width: 17px;
      height: 17px;
      cursor: pointer;
      flex-shrink: 0;
    }

    .ingredients-list li.checked span {
      text-decoration: line-through;
      color: var(--ink-muted);
    }

    .steps-list {
      padding-left: 20px;
      margin: 0 0 22px;
      max-width: 68ch;
    }

    .steps-list li {
      margin-bottom: 11px;
      font-size: 0.98rem;
    }

    .notes-box {
      background: var(--surface-soft);
      border-radius: 12px;
      padding: 12px 16px;
      font-size: 0.92rem;
      margin-bottom: 18px;
      max-width: 68ch;
    }

    .source-link-card {
      display: inline-flex;
      align-items: center;
      gap: 9px;
      padding: 9px 14px;
      margin-bottom: 20px;
      background: var(--accent-soft);
      border: 1px solid var(--border);
      border-radius: 12px;
      color: var(--ink);
      text-decoration: none;
      font-size: 0.9rem;
      font-weight: 600;
      transition: border-color 0.15s ease, transform 0.15s ease;
    }

    .source-link-card:hover {
      border-color: var(--accent);
      transform: translateY(-1px);
    }

    .source-link-card svg {
      width: 17px;
      height: 17px;
      color: var(--accent);
      flex-shrink: 0;
    }

    .source-link-host {
      font-weight: 400;
      color: var(--ink-muted);
      font-size: 0.84rem;
    }

    .tags-row {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-top: 12px;
    }

    .tag {
      font-size: 0.78rem;
      background: var(--bg);
      border: 1px solid var(--border);
      color: var(--ink-muted);
      padding: 3px 9px;
      border-radius: 999px;
    }

    .photo-panel {
      display: flex;
      flex-direction: column;
      gap: 10px;
    }

    .photo-tabs {
      display: flex;
      gap: 6px;
      flex-wrap: wrap;
    }

    .photo-frame {
      border: 1px solid var(--border);
      border-radius: 12px;
      overflow: hidden;
      background: #1C1816;
      cursor: zoom-in;
    }

    .photo-frame img {
      width: 100%;
      height: auto;
      display: block;
    }

    .photo-caption {
      font-size: 0.8rem;
      color: var(--ink-muted);
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    /* Fullscreen Lightbox */
    .lightbox {
      position: fixed;
      inset: 0;
      background: rgba(15, 12, 10, 0.92);
      display: none;
      align-items: center;
      justify-content: center;
      padding: 20px;
      z-index: 2500;
      cursor: zoom-out;
    }

    .lightbox.open { display: flex; }

    .lightbox img {
      max-width: 96vw;
      max-height: 94vh;
      border-radius: 8px;
      box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
    }

    /* Floating Assistant Button & Drawer */
    .chat-fab {
      position: fixed;
      right: 20px;
      bottom: calc(20px + env(safe-area-inset-bottom, 0px));
      z-index: 1500;
      border: none;
      background: var(--accent);
      color: #FFFFFF;
      padding: 13px 20px;
      border-radius: 999px;
      font-family: var(--font-body);
      font-size: 0.96rem;
      font-weight: 600;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      gap: 9px;
      box-shadow: 0 10px 28px rgba(42, 33, 27, 0.24);
      transition: transform 0.2s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.2s ease;
    }

    .chat-fab:hover {
      transform: translateY(-2px);
      box-shadow: 0 14px 32px rgba(42, 33, 27, 0.3);
    }

    .chat-fab svg {
      width: 20px;
      height: 20px;
    }

    .chat-drawer {
      position: fixed;
      right: 18px;
      bottom: calc(18px + env(safe-area-inset-bottom, 0px));
      width: min(430px, calc(100vw - 24px));
      height: min(640px, calc(100dvh - 36px));
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 20px;
      box-shadow: 0 22px 54px rgba(28, 20, 15, 0.26);
      display: flex;
      flex-direction: column;
      overflow: hidden;
      z-index: 1800;
      opacity: 0;
      pointer-events: none;
      transform: translateY(16px) scale(0.98);
      transition: opacity 0.22s cubic-bezier(0.22, 1, 0.36, 1), transform 0.22s cubic-bezier(0.22, 1, 0.36, 1);
    }

    .chat-drawer.open {
      opacity: 1;
      pointer-events: auto;
      transform: translateY(0) scale(1);
    }

    @media (max-width: 600px) {
      .chat-drawer {
        right: 0;
        left: 0;
        bottom: 0;
        width: 100%;
        height: min(78dvh, 620px);
        border-radius: 20px 20px 0 0;
        border-bottom: none;
      }
    }

    .chat-header {
      background: var(--surface-soft);
      border-bottom: 1px solid var(--border);
      padding: 13px 16px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
    }

    .chat-header-title {
      display: flex;
      flex-direction: column;
      min-width: 0;
    }

    .chat-header-title strong {
      font-family: var(--font-heading);
      font-size: 1.05rem;
      color: var(--ink);
    }

    .chat-context-pill {
      font-size: 0.78rem;
      color: var(--ink-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
    }

    .chat-header-actions {
      display: flex;
      align-items: center;
      gap: 6px;
      flex-shrink: 0;
    }

    .icon-btn {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      width: 34px;
      height: 34px;
      border-radius: 10px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      transition: background-color 0.15s, border-color 0.15s;
    }

    .icon-btn:hover {
      background: var(--bg);
      border-color: var(--accent);
    }

    .icon-btn svg {
      width: 17px;
      height: 17px;
    }

    .undo-btn {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      height: 34px;
      padding: 0 10px;
      border-radius: 10px;
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
      display: none;
      align-items: center;
      gap: 5px;
    }

    .undo-btn.visible {
      display: inline-flex;
    }

    .undo-btn:hover {
      border-color: var(--accent);
      background: var(--accent-soft);
    }

    .undo-btn svg {
      width: 15px;
      height: 15px;
    }

    /* PIN view */
    .pin-gate {
      padding: 28px 22px;
      display: flex;
      flex-direction: column;
      gap: 14px;
      margin: auto 0;
      text-align: center;
    }

    .pin-gate h2 {
      margin: 0;
      font-family: var(--font-heading);
      font-size: 1.25rem;
    }

    .pin-gate p {
      margin: 0;
      font-size: 0.92rem;
      color: var(--ink-muted);
    }

    .pin-row {
      display: flex;
      gap: 8px;
      margin-top: 6px;
    }

    .pin-row input {
      flex: 1;
      padding: 12px 14px;
      border: 1.5px solid var(--border);
      border-radius: 12px;
      font-size: 1.05rem;
      text-align: center;
      background: var(--bg);
      color: var(--ink);
    }

    .pin-error {
      color: var(--err-ink);
      font-size: 0.85rem;
      min-height: 1.2em;
    }

    /* Messages area */
    .chat-messages {
      flex: 1;
      overflow-y: auto;
      padding: 16px;
      display: flex;
      flex-direction: column;
      gap: 12px;
      background: var(--bg);
    }

    .msg {
      max-width: 87%;
      padding: 11px 14px;
      border-radius: 15px;
      font-size: 0.95rem;
      line-height: 1.48;
      word-wrap: break-word;
      white-space: pre-wrap;
    }

    .msg.assistant {
      align-self: flex-start;
      background: var(--surface);
      border: 1px solid var(--border);
      color: var(--ink);
      border-bottom-left-radius: 4px;
      box-shadow: 0 2px 6px rgba(42, 33, 27, 0.04);
    }

    .msg.user {
      align-self: flex-end;
      background: var(--accent);
      color: #FFFFFF;
      border-bottom-right-radius: 4px;
    }

    .msg.status-note {
      align-self: center;
      max-width: 94%;
      background: var(--ok-bg);
      color: var(--ok-ink);
      font-size: 0.83rem;
      font-weight: 600;
      padding: 6px 12px;
      border-radius: 999px;
    }

    .msg .chat-thumbs-row {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      margin-bottom: 6px;
    }

    .msg img.chat-thumb {
      display: block;
      max-width: 150px;
      max-height: 150px;
      object-fit: cover;
      border-radius: 10px;
      border: 1px solid rgba(255, 255, 255, 0.3);
    }

    .quick-prompts {
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      padding: 8px 14px;
      background: var(--bg);
      border-top: 1px solid var(--border);
    }

    .quick-chip {
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      padding: 5px 11px;
      border-radius: 999px;
      font-size: 0.8rem;
      cursor: pointer;
      transition: border-color 0.15s, background-color 0.15s;
    }

    .quick-chip:hover {
      border-color: var(--accent);
      background: var(--accent-soft);
    }

    /* Quick Import Tray (Photo / URL) */
    .import-tray {
      display: none;
      flex-direction: column;
      gap: 10px;
      padding: 12px 14px;
      background: var(--surface-soft);
      border-top: 1px solid var(--border);
    }

    .import-tray.visible {
      display: flex;
    }

    .import-tray-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 8px;
    }

    .import-tray-head strong {
      font-size: 0.88rem;
      color: var(--ink);
    }

    .import-tray-close {
      border: none;
      background: transparent;
      color: var(--ink-muted);
      font-size: 0.82rem;
      font-weight: 600;
      cursor: pointer;
      padding: 3px 6px;
      border-radius: 6px;
    }

    .import-tray-close:hover {
      color: var(--ink);
      background: var(--surface);
    }

    .import-paste-cta {
      width: 100%;
      min-height: 44px;
      border: 1.5px solid var(--accent);
      background: var(--accent);
      color: #FFFFFF;
      border-radius: 12px;
      padding: 10px 12px;
      font-family: var(--font-body);
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      transition: filter 0.15s ease, transform 0.15s ease;
    }

    .import-paste-cta:hover {
      filter: brightness(0.95);
    }

    .import-paste-cta svg {
      width: 18px;
      height: 18px;
      color: currentColor;
      flex-shrink: 0;
    }

    .import-photo-cta {
      width: 100%;
      min-height: 44px;
      border: 1.5px dashed var(--accent);
      background: var(--surface);
      color: var(--ink);
      border-radius: 12px;
      padding: 10px 12px;
      font-family: var(--font-body);
      font-size: 0.88rem;
      font-weight: 600;
      cursor: pointer;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 8px;
      transition: background-color 0.15s ease;
    }

    .import-photo-cta:hover {
      background: var(--accent-soft);
    }

    .import-photo-cta svg {
      width: 18px;
      height: 18px;
      color: var(--accent);
      flex-shrink: 0;
    }

    .import-url-form {
      display: flex;
      gap: 7px;
      align-items: flex-end;
    }

    .import-url-form textarea {
      flex: 1;
      min-width: 0;
      resize: none;
      max-height: 112px;
      padding: 9px 12px;
      border: 1.5px solid var(--border);
      border-radius: 11px;
      background: var(--surface);
      color: var(--ink);
      font-family: var(--font-body);
      font-size: 0.88rem;
      line-height: 1.38;
      outline: none;
    }

    .import-url-form textarea::placeholder {
      color: var(--ink-muted);
      opacity: 0.88;
    }

    .import-url-form textarea:focus {
      border-color: var(--accent);
    }

    .import-url-submit {
      min-height: 42px;
      border: 1px solid var(--accent);
      background: var(--accent);
      color: #FFFFFF;
      padding: 9px 13px;
      border-radius: 11px;
      font-family: var(--font-body);
      font-size: 0.86rem;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      flex-shrink: 0;
    }

    .import-url-submit:hover {
      filter: brightness(0.95);
    }

    .import-tray-hint {
      margin: 0;
      font-size: 0.78rem;
      color: var(--ink-muted);
      line-height: 1.35;
    }

    .photo-preview-bar {
      display: none;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      padding: 8px 14px;
      background: var(--surface-soft);
      border-top: 1px solid var(--border);
      font-size: 0.84rem;
    }

    .photo-preview-bar.visible {
      display: flex;
    }

    .photo-preview-list {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .preview-item {
      position: relative;
      width: 44px;
      height: 44px;
    }

    .preview-item img {
      width: 44px;
      height: 44px;
      object-fit: cover;
      border-radius: 8px;
      border: 1px solid var(--border);
      display: block;
    }

    .preview-remove {
      position: absolute;
      top: -6px;
      right: -6px;
      width: 20px;
      height: 20px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--ink);
      font-size: 0.82rem;
      line-height: 1;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      padding: 0;
      box-shadow: var(--shadow);
    }

    .preview-add-more {
      height: 44px;
      padding: 0 10px;
      border-radius: 8px;
      border: 1px dashed var(--accent);
      background: var(--surface);
      color: var(--ink);
      font-size: 0.78rem;
      font-weight: 600;
      cursor: pointer;
    }

    .preview-add-more:hover {
      background: var(--accent-soft);
    }

    .chat-composer {
      padding: 10px 12px calc(10px + env(safe-area-inset-bottom, 0px));
      background: var(--surface);
      border-top: 1px solid var(--border);
      display: flex;
      align-items: flex-end;
      gap: 7px;
    }

    .chat-composer textarea {
      flex: 1;
      resize: none;
      border: 1.5px solid var(--border);
      border-radius: 14px;
      padding: 9px 12px;
      font-family: var(--font-body);
      font-size: 0.96rem;
      line-height: 1.4;
      max-height: 110px;
      background: var(--bg);
      color: var(--ink);
      outline: none;
    }

    .chat-composer textarea:focus {
      border-color: var(--accent);
    }

    .composer-btn {
      border: 1px solid var(--border);
      background: var(--bg);
      color: var(--ink);
      width: 40px;
      height: 40px;
      border-radius: 12px;
      cursor: pointer;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
      transition: background-color 0.15s, border-color 0.15s, color 0.15s;
    }

    .composer-btn:hover {
      border-color: var(--accent);
    }

    .composer-btn.active-tray {
      background: var(--accent-soft);
      border-color: var(--accent);
      color: var(--accent);
    }

    .composer-btn.recording {
      background: var(--err-bg);
      border-color: var(--err-ink);
      color: var(--err-ink);
    }

    .composer-btn.send {
      background: var(--accent);
      border-color: var(--accent);
      color: #FFFFFF;
    }

    .composer-btn:disabled {
      opacity: 0.5;
      cursor: not-allowed;
    }

    .composer-btn svg {
      width: 19px;
      height: 19px;
    }

    .typing-status {
      color: var(--ink-muted);
      font-style: italic;
      font-size: 0.9rem;
    }

    /* ---------------- Recettes en cours (barre "En cuisine") ---------------- */
    .cooking-bar {
      position: fixed;
      left: 50%;
      bottom: calc(14px + env(safe-area-inset-bottom, 0px));
      transform: translateX(-50%);
      z-index: 1200;
      display: none;
      align-items: center;
      gap: 8px;
      max-width: min(760px, calc(100vw - 24px));
      padding: 6px;
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: 16px;
      box-shadow: var(--shadow-lg);
    }

    body.has-cooking .cooking-bar { display: flex; }

    .cooking-bar-label {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 0 4px 0 8px;
      font-size: 0.74rem;
      font-weight: 700;
      letter-spacing: 0.06em;
      text-transform: uppercase;
      color: var(--ink-muted);
      white-space: nowrap;
    }

    .cooking-bar-label svg { width: 16px; height: 16px; color: var(--accent); }

    .cooking-tabs {
      display: flex;
      gap: 6px;
      overflow-x: auto;
      scrollbar-width: none;
      scroll-snap-type: x proximity;
      min-width: 0;
    }

    .cooking-tabs::-webkit-scrollbar { display: none; }

    .cooking-tab {
      flex: 0 0 auto;
      display: flex;
      flex-direction: column;
      align-items: flex-start;
      justify-content: center;
      min-height: 44px;
      max-width: 13.5em;
      padding: 5px 12px;
      border-radius: 11px;
      border: 1px solid var(--border);
      background: var(--surface-soft);
      color: var(--ink);
      font: inherit;
      text-align: left;
      cursor: pointer;
      scroll-snap-align: start;
      transition: background-color 0.15s, border-color 0.15s, color 0.15s;
    }

    .cooking-tab:hover { border-color: var(--accent); }

    .cooking-tab .ct-title {
      max-width: 100%;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      font-size: 0.9rem;
      font-weight: 600;
      line-height: 1.25;
    }

    .cooking-tab .ct-progress {
      font-size: 0.74rem;
      color: var(--ink-muted);
      line-height: 1.2;
    }

    .cooking-tab.active {
      background: var(--accent);
      border-color: var(--accent);
      color: #FFFFFF;
    }

    .cooking-tab.active .ct-progress { color: rgba(255, 255, 255, 0.85); }

    .cooking-add {
      flex: 0 0 auto;
      width: 44px;
      height: 44px;
      border-radius: 11px;
      border: 1px dashed var(--ink-muted);
      background: transparent;
      color: var(--ink-muted);
      font-size: 1.4rem;
      line-height: 1;
      cursor: pointer;
      display: none;
    }

    .cooking-add:hover { color: var(--accent); border-color: var(--accent); }
    body.detail-open .cooking-add { display: inline-block; }

    body.has-cooking main { padding-bottom: 150px; }
    body.has-cooking .modal-backdrop { padding-bottom: 150px; }
    body.has-cooking .chat-fab { bottom: calc(84px + env(safe-area-inset-bottom, 0px)); }

    .card.is-cooking { border-color: var(--accent); }
    .cooking-flag {
      font-size: 0.72rem;
      font-weight: 700;
      color: var(--accent);
      white-space: nowrap;
    }

    /* Étapes cochables pour reprendre là où on en était */
    .steps-hint {
      margin: -6px 0 12px;
      font-size: 0.82rem;
      color: var(--ink-muted);
    }

    .steps-list li {
      cursor: pointer;
      border-radius: 8px;
      padding: 4px 8px;
      margin-left: -8px;
      transition: background-color 0.15s, color 0.15s;
    }

    .steps-list li:hover { background: var(--surface-soft); }
    .steps-list li.done {
      opacity: 0.5;
      text-decoration: line-through;
    }
    .steps-list li.current {
      background: var(--surface-soft);
      box-shadow: inset 3px 0 0 var(--accent);
    }

    .btn-finish-bottom {
      display: flex;
      justify-content: center;
      width: 100%;
      max-width: 68ch;
      min-height: 48px;
      margin: 0 0 22px;
      font-size: 0.98rem;
      font-weight: 600;
    }

    /* Transition lors du passage d'une recette en cours à l'autre */
    @keyframes cookSlideFromRight { from { opacity: 0.2; transform: translateX(42px); } to { opacity: 1; transform: none; } }
    @keyframes cookSlideFromLeft { from { opacity: 0.2; transform: translateX(-42px); } to { opacity: 1; transform: none; } }
    .modal.slide-from-right { animation: cookSlideFromRight 0.22s cubic-bezier(0.22, 1, 0.36, 1); }
    .modal.slide-from-left { animation: cookSlideFromLeft 0.22s cubic-bezier(0.22, 1, 0.36, 1); }

    .app-toast {
      position: fixed;
      left: 50%;
      bottom: calc(150px + env(safe-area-inset-bottom, 0px));
      transform: translate(-50%, 12px);
      z-index: 2600;
      display: flex;
      align-items: center;
      gap: 12px;
      width: max-content;
      max-width: min(520px, calc(100vw - 24px));
      padding: 11px 14px 11px 16px;
      background: var(--ink);
      color: var(--bg);
      border-radius: 12px;
      box-shadow: var(--shadow-lg);
      font-size: 0.9rem;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease, transform 0.2s ease;
    }

    .app-toast.show { opacity: 1; transform: translate(-50%, 0); pointer-events: auto; }

    .btn-courses { margin: 0 0 12px; }

    .app-toast button {
      border: none;
      background: transparent;
      color: inherit;
      font: inherit;
      font-weight: 700;
      text-decoration: underline;
      cursor: pointer;
      padding: 6px 4px;
      white-space: nowrap;
    }

    /* Garde-fous : le CSS personnalisable du site peut repeindre tous les boutons ;
       l'onglet actif doit rester distinguable des autres quel que soit le thème. */
    .cooking-bar .cooking-tab {
      background: var(--surface-soft) !important;
      color: var(--ink) !important;
      border: 1px solid var(--border) !important;
    }
    .cooking-bar .cooking-tab .ct-title { color: inherit !important; font-weight: 600 !important; }
    .cooking-bar .cooking-tab .ct-progress { color: var(--ink-muted) !important; font-weight: 400 !important; }
    .cooking-bar .cooking-tab.active {
      background: var(--accent) !important;
      border-color: var(--accent) !important;
      color: #FFFFFF !important;
    }
    .cooking-bar .cooking-tab.active .ct-progress { color: rgba(255, 255, 255, 0.85) !important; }
    .cooking-bar .cooking-add {
      background: transparent !important;
      color: var(--ink-muted) !important;
      border: 1px dashed var(--ink-muted) !important;
    }
    .app-toast .app-toast-action {
      background: transparent !important;
      color: inherit !important;
      border: none !important;
    }

    @media (max-width: 600px) {
      .cooking-bar {
        left: 8px;
        right: 8px;
        transform: none;
        max-width: none;
      }
      .cooking-bar-label span { display: none; }
      .cooking-bar-label { padding: 0 2px 0 6px; }
    }

    @media (prefers-reduced-motion: reduce) {
      .modal.slide-from-right, .modal.slide-from-left { animation: none; }
    }

    /* === Assistant vocal Gemini Live (blindé contre customSiteCss) === */
    .voice-dock {
      position: fixed;
      left: 50%;
      bottom: calc(16px + env(safe-area-inset-bottom, 0px));
      transform: translateX(-50%);
      width: min(680px, calc(100vw - 24px));
      z-index: 120;
      display: none;
      flex-direction: column;
      gap: 10px;
      padding: 14px 16px;
      border-radius: 18px;
      background: #1B1512 !important;
      color: #FAF3EC !important;
      border: 1.5px solid #4A3B33 !important;
      box-shadow: 0 18px 46px rgba(0, 0, 0, 0.42);
      font-family: var(--font-sans);
    }

    .voice-dock.open { display: flex; }

    body.has-cooking .voice-dock {
      bottom: calc(82px + env(safe-area-inset-bottom, 0px));
    }

    body.has-voice-dock main { padding-bottom: 220px; }
    body.has-voice-dock .modal-backdrop { padding-bottom: 220px; }
    body.has-voice-dock .chat-fab { display: none; }

    .voice-dock .vd-top {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 10px;
      flex-wrap: wrap;
    }

    .voice-dock .vd-status {
      display: inline-flex;
      align-items: center;
      gap: 9px;
      font-size: 0.94rem;
      font-weight: 700;
      color: #FAF3EC !important;
      line-height: 1.35;
    }

    .voice-dock .vd-dot {
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background: #CBB9AA;
      flex-shrink: 0;
    }

    .voice-dock.listen .vd-dot { background: #67D994; }
    .voice-dock.speak .vd-dot { background: #82BDFB; }
    .voice-dock.paused .vd-dot { background: #F4BE5E; }
    .voice-dock.error .vd-dot { background: #F7827E; }

    .voice-dock .vd-actions {
      display: flex;
      align-items: center;
      gap: 8px;
      flex-wrap: wrap;
    }

    .voice-dock .vd-select {
      font: inherit;
      font-size: 0.84rem;
      padding: 6px 10px;
      border-radius: 10px !important;
      border: 1px solid #4A3B33 !important;
      background: #2A211D !important;
      color: #FAF3EC !important;
      max-width: 150px;
    }

    .voice-dock .vd-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 6px;
      font: inherit;
      font-size: 0.86rem;
      font-weight: 650;
      line-height: 1.3;
      padding: 7px 13px !important;
      border-radius: 10px !important;
      border: 1px solid #4A3B33 !important;
      background: #2E2520 !important;
      color: #FAF3EC !important;
      cursor: pointer;
    }

    .voice-dock .vd-btn:hover:not(:disabled) {
      background: #3D312B !important;
      color: #FAF3EC !important;
    }

    .voice-dock .vd-btn.vd-danger {
      background: #421E1E !important;
      border-color: #B94743 !important;
      color: #FFE2E1 !important;
    }

    .voice-dock .vd-btn.vd-danger:hover:not(:disabled) {
      background: #572727 !important;
    }

    .voice-dock .vd-btn.vd-resume {
      width: 100%;
      padding: 13px 16px !important;
      font-size: 1rem;
      background: #E4AE4C !important;
      border-color: #E4AE4C !important;
      color: #1B1306 !important;
    }

    .voice-dock .vd-btn.vd-resume:hover:not(:disabled) {
      background: #F0BE62 !important;
      color: #1B1306 !important;
    }

    .voice-dock .vd-btn.vd-resume[hidden] { display: none; }

    .voice-dock .vd-transcript {
      font-size: 0.92rem;
      line-height: 1.4;
      color: #D7C6B8 !important;
      margin: 0;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .voice-dock .vd-timers {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
    }

    .voice-dock .vd-timers:empty { display: none; }

    .voice-dock .vd-timer-chip {
      display: inline-flex;
      align-items: center;
      gap: 8px;
      padding: 6px 11px;
      border-radius: 10px;
      background: #2A211D;
      border: 1px solid #D96B4B;
      color: #FAF3EC;
      font-size: 0.88rem;
      font-variant-numeric: tabular-nums;
    }

    .voice-dock .vd-timer-chip.ringing {
      background: #473314;
      border-color: #F4BE5E;
      color: #FFF4DC;
    }

    .voice-dock .vd-timer-chip button {
      padding: 2px 8px !important;
      font-size: 0.8rem;
      border-radius: 7px !important;
      border: 1px solid #5B493F !important;
      background: #3A2E28 !important;
      color: #FAF3EC !important;
      cursor: pointer;
    }

    .voice-dock .vd-pin-form {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }

    .voice-dock .vd-pin-form[hidden] { display: none; }

    .voice-dock .vd-pin-input {
      flex: 1 1 140px;
      font: inherit;
      font-size: 0.92rem;
      padding: 8px 12px;
      border-radius: 10px;
      border: 1px solid #4A3B33;
      background: #120E0C;
      color: #FAF3EC;
    }

    @media print {
      header, main, .modal-actions, .photo-panel, .lightbox, .chat-fab, .chat-drawer, .cooking-bar, .voice-dock, .app-toast, .steps-hint, .btn-courses, .btn-finish-bottom { display: none !important; }
      .modal-backdrop { position: static; background: none; padding: 0; display: block !important; }
      .modal { box-shadow: none; max-width: none; }
      .modal-body { display: block; padding: 12px 0; }
      body { background: #fff; }
    }
  </style>
  <style id="customSiteCss">__CUSTOM_CSS__</style>
</head>
<body>
  <header>
    <div class="container">
      <div class="brand-row">
        <div class="brand-titles">
          <h1 id="siteTitle">Carnet de Recettes de Myriam</h1>
          <div class="subtitle" id="headerStats"></div>
        </div>
        <div class="header-actions">
          <button class="btn-secondary-pill" id="headerVoiceBtn" type="button" title="Chercher ou cuisiner à la voix">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path>
              <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
              <line x1="12" y1="19" x2="12" y2="22"></line>
            </svg>
            <span>Parler</span>
          </button>
          <button class="btn-secondary-pill" id="headerAddBtn" type="button">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
              <line x1="12" y1="5" x2="12" y2="19"></line>
              <line x1="5" y1="12" x2="19" y2="12"></line>
            </svg>
            <span>Ajouter une recette</span>
          </button>
          <button class="btn-primary" id="headerChatBtn" type="button">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
            </svg>
            <span>Discuter &amp; Modifier</span>
          </button>
        </div>
      </div>

      <div class="search-bar">
        <form class="search-input-wrap" id="searchForm" role="search" action="#">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <circle cx="11" cy="11" r="8"></circle>
            <line x1="21" y1="21" x2="16.65" y2="16.65"></line>
          </svg>
          <input type="text" id="searchInput" placeholder="Rechercher une recette, un ingrédient…" autocomplete="off" enterkeyhint="search" />
          <button id="clearSearch" type="button" title="Effacer" aria-label="Effacer la recherche">&times;</button>
          <button class="search-voice-btn" id="searchVoiceBtn" type="button" title="Rechercher ou cuisiner à la voix" aria-label="Rechercher à la voix">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path>
              <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
              <line x1="12" y1="19" x2="12" y2="22"></line>
            </svg>
          </button>
        </form>

        <select id="statusFilter" class="filter-select" aria-label="Filtrer par statut">
          <option value="all">Tous les statuts</option>
          <option value="complete">Complètes</option>
          <option value="a_verifier">À vérifier</option>
          <option value="incomplete">Incomplètes</option>
        </select>

        <select id="applianceFilter" class="filter-select" aria-label="Filtrer par appareil">
          <option value="all">Tous les appareils</option>
        </select>
      </div>

      <div class="pills" id="categoryPills"></div>
    </div>
  </header>

  <main>
    <div class="container">
      <div class="results-meta">
        <div id="resultsCount"></div>
        <div id="welcomeTip">Touchez une recette pour cocher les ingrédients, voir la photo manuscrite ou la compléter en discutant.</div>
      </div>
      <div class="grid" id="recipeGrid"></div>
      <div class="empty-state" id="emptyState" style="display:none;">
        Aucune recette ne correspond à cette recherche.
      </div>
    </div>
  </main>

  <div class="modal-backdrop" id="modalBackdrop" role="dialog" aria-modal="true">
    <div class="modal" id="modalContent"></div>
  </div>

  <div class="lightbox" id="lightbox" title="Toucher pour fermer"></div>

  <!-- Recettes en cours : barre persistante pour passer d'une recette à l'autre -->
  <nav class="cooking-bar" id="cookingBar" aria-label="Recettes en cours">
    <div class="cooking-bar-label" aria-hidden="true">
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
        <path d="M4 11h16v6a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4z"></path>
        <path d="M2 11h20"></path>
        <path d="M9 7c0-1.5 1-2 1-3.5M14 7c0-1.5 1-2 1-3.5"></path>
      </svg>
      <span>En cuisine</span>
    </div>
    <div class="cooking-tabs" id="cookingTabs" role="tablist"></div>
    <button class="cooking-add" id="cookingAddBtn" type="button" title="Démarrer une autre recette" aria-label="Démarrer une autre recette">+</button>
  </nav>

  <!-- Assistant vocal Gemini Live (recherche vocale + mode cuisine mains libres) -->
  <aside class="voice-dock" id="voiceDock" aria-label="Assistant vocal de cuisine">
    <div class="vd-top">
      <div class="vd-status" role="status" aria-live="polite">
        <span class="vd-dot" aria-hidden="true"></span>
        <span id="vdStatusText">Prêt</span>
      </div>
      <div class="vd-actions">
        <select id="vdVoiceSelect" class="vd-select" aria-label="Voix de l'assistant">
          <option value="Aoede">Voix Aoede</option>
          <option value="Sulafat">Voix Sulafat</option>
          <option value="Achird">Voix Achird</option>
          <option value="Kore">Voix Kore</option>
          <option value="Puck">Voix Puck</option>
          <option value="Charon">Voix Charon</option>
        </select>
        <button class="vd-btn" id="vdPauseBtn" type="button">Pause</button>
        <button class="vd-btn vd-danger" id="vdStopBtn" type="button">Arrêter</button>
      </div>
    </div>
    <form class="vd-pin-form" id="vdPinForm" hidden>
      <input class="vd-pin-input" type="password" id="vdPinInput" placeholder="Code du carnet pour activer la voix" autocomplete="current-password" required />
      <button class="vd-btn" type="submit" id="vdPinSubmit">Valider</button>
    </form>
    <p class="vd-transcript" id="vdTranscript">Parle librement : « cherche un gâteau au chocolat », « étape suivante », « lance un minuteur de 10 minutes »…</p>
    <button class="vd-btn vd-resume" id="vdResumeBtn" type="button" hidden>En veille (0 crédit) : toucher ici pour reprendre l'écoute</button>
    <div class="vd-timers" id="vdTimers" aria-live="polite"></div>
    <audio id="vdRemoteAudio" autoplay playsinline></audio>
  </aside>

  <div class="app-toast" id="appToast" role="status" aria-live="polite"></div>

  <!-- Floating Chat Button -->
  <button class="chat-fab" id="chatFab" type="button" aria-label="Ouvrir l'assistant du carnet">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
    </svg>
    <span>Discuter</span>
  </button>

  <!-- Conversational Assistant Drawer -->
  <aside class="chat-drawer" id="chatDrawer" aria-label="Assistant du carnet">
    <div class="chat-header">
      <div class="chat-header-title">
        <strong id="assistantTitle">Assistant du Carnet</strong>
        <span class="chat-context-pill" id="chatContextLabel">Tout le carnet</span>
      </div>
      <div class="chat-header-actions">
        <button class="undo-btn" id="undoBtn" type="button" title="Annuler la dernière modification">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M3 7v6h6"></path>
            <path d="M21 17a9 9 0 0 0-9-9 9 9 0 0 0-6 2.3L3 13"></path>
          </svg>
          <span>Annuler</span>
        </button>
        <button class="icon-btn" id="chatCloseBtn" type="button" title="Réduire la discussion" aria-label="Fermer la discussion">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="18" y1="6" x2="6" y2="18"></line>
            <line x1="6" y1="6" x2="18" y2="18"></line>
          </svg>
        </button>
      </div>
    </div>

    <!-- PIN Screen (first time only) -->
    <div class="pin-gate" id="pinGate" style="display:none;">
      <h2>Code personnel</h2>
      <p>Entre ton petit code secret une seule fois sur cet appareil pour pouvoir modifier tes recettes et le site.</p>
      <form class="pin-row" id="pinForm">
        <input type="password" id="pinInput" inputmode="text" placeholder="Code secret" autocomplete="current-password" required />
        <button class="btn-primary" type="submit" id="pinSubmitBtn">Valider</button>
      </form>
      <div class="pin-error" id="pinError"></div>
    </div>

    <!-- Active Chat View -->
    <div id="chatActiveView" style="display:flex; flex-direction:column; flex:1; min-height:0;">
      <div class="chat-messages" id="chatMessages"></div>

      <div class="quick-prompts" id="quickPrompts"></div>

      <div class="import-tray" id="importTray">
        <div class="import-tray-head">
          <strong>Ajouter une recette (Gemini, photo ou lien)</strong>
          <button class="import-tray-close" type="button" id="closeImportTrayBtn">Fermer</button>
        </div>
        <button class="import-paste-cta" type="button" id="trayPasteBtn">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <rect x="9" y="2" width="6" height="4" rx="1"></rect>
            <path d="M9 4H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-3"></path>
            <polyline points="9 14 11.2 16.2 15.5 11.8"></polyline>
          </svg>
          <span>Coller depuis Gemini (texte ou lien copié)</span>
        </button>
        <button class="import-photo-cta import-secondary-btn" type="button" id="trayPhotoBtn">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path>
            <circle cx="12" cy="13" r="4"></circle>
          </svg>
          <span>Prendre ou choisir des photos (1 à 4 pages)</span>
        </button>
        <form class="import-url-form" id="urlImportForm">
          <textarea id="urlImportInput" rows="2" placeholder="Ou coller ici la recette Gemini ou un lien (site, vidéo)…"></textarea>
          <button class="import-url-submit" type="submit">Ajouter</button>
        </form>
        <p class="import-tray-hint">Dans Gemini : touche « Copier » sous la recette (ou « Partager » vers Recettes Myriam), puis « Coller depuis Gemini ».</p>
      </div>

      <div class="photo-preview-bar" id="photoPreviewBar">
        <div class="photo-preview-list" id="photoPreviewSlot"></div>
        <button class="btn" type="button" id="removePhotoBtn">Tout retirer</button>
      </div>

      <form class="chat-composer" id="chatForm">
        <input type="file" id="photoInput" accept="image/*" multiple style="display:none;" />
        <button class="composer-btn" type="button" id="photoBtn" title="Prendre ou joindre une ou plusieurs photos" aria-label="Joindre une photo">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
            <path d="M23 19a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h4l2-3h6l2 3h4a2 2 0 0 1 2 2z"></path>
            <circle cx="12" cy="13" r="4"></circle>
          </svg>
        </button>
        <button class="composer-btn" type="button" id="linkBtn" title="Importer depuis un lien (site, image ou vidéo)" aria-label="Importer depuis un lien">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
            <path d="M10 13a5 5 0 0 0 7.54.54l3-3a5 5 0 0 0-7.07-7.07l-1.72 1.71"></path>
            <path d="M14 11a5 5 0 0 0-7.54-.54l-3 3a5 5 0 0 0 7.07 7.07l1.71-1.71"></path>
          </svg>
        </button>
        <button class="composer-btn" type="button" id="micBtn" title="Dicter à la voix" aria-label="Dicter à la voix">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 1a3 3 0 0 0-3 3v8a3 3 0 0 0 6 0V4a3 3 0 0 0-3-3z"></path>
            <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
            <line x1="12" y1="19" x2="12" y2="23"></line>
            <line x1="8" y1="23" x2="16" y2="23"></line>
          </svg>
        </button>
        <textarea id="chatInput" rows="1" placeholder="Écris, dicte ou colle un lien…"></textarea>
        <button class="composer-btn send" type="submit" id="sendBtn" title="Envoyer" aria-label="Envoyer">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <line x1="22" y1="2" x2="11" y2="13"></line>
            <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
          </svg>
        </button>
      </form>
    </div>
  </aside>

  <script>
    let RECIPES = __RECIPES_JSON__;
    let SITE_CONFIG = __SITE_CONFIG_JSON__;

    const STATUS_LABELS = {
      complete: "Complète",
      a_verifier: "À vérifier",
      incomplete: "Incomplète"
    };

    const PIN_STORAGE_KEY = "myriam_carnet_pin_v1";

    const MAX_PENDING_PHOTOS = 4;

    const state = {
      query: "",
      category: "all",
      status: "all",
      appliance: "all",
      activeRecipe: null,
      activePhotoIdx: 0,
      chatOpen: false,
      chatBusy: false,
      importTrayOpen: false,
      canUndo: false,
      pin: localStorage.getItem(PIN_STORAGE_KEY) || "",
      pendingImages: [], // Array<{ mimeType, dataBase64, previewUrl }>
      history: []
    };

    /* ---------------- Recettes en cours ("En cuisine") ----------------
       Toute recette ouverte devient "en cours" : on mémorise sa progression
       (ingrédients cochés, étapes faites, photo affichée, position de lecture)
       pour pouvoir y revenir d'un geste, même après une autre recherche. */
    const COOKING_STORAGE_KEY = "myriam_carnet_cooking_v1";
    const SWIPE_HINT_KEY = "myriam_carnet_swipe_hint_v1";
    const COOKING_MAX = 4;
    const COOKING_TTL_MS = 12 * 60 * 60 * 1000; // le repas d'hier ne reste pas affiché

    const cooking = {
      list: [], // Array<{ slug, ing: number[], steps: number[], photoIdx, scroll, nIng, nSteps, lastSeen }>
      load() {
        try {
          const raw = JSON.parse(localStorage.getItem(COOKING_STORAGE_KEY) || "[]");
          const now = Date.now();
          this.list = Array.isArray(raw)
            ? raw.filter(e => e && typeof e.slug === "string" && now - (e.lastSeen || 0) < COOKING_TTL_MS)
            : [];
        } catch {
          this.list = [];
        }
      },
      save() {
        try { localStorage.setItem(COOKING_STORAGE_KEY, JSON.stringify(this.list)); } catch { /* quota / mode privé */ }
      },
      get(slug) {
        return this.list.find(e => e.slug === slug) || null;
      },
      prune() {
        const before = this.list.length;
        this.list = this.list.filter(e => RECIPES.some(r => r.slug === e.slug));
        if (this.list.length !== before) this.save();
      },
      // Remet à zéro la progression si la recette a été modifiée entre-temps (indices devenus faux).
      sync(recipe) {
        const e = this.get(recipe.slug);
        if (!e) return null;
        const nIng = (recipe.ingredients || []).length;
        const nSteps = (recipe.steps || []).length;
        if (e.nIng !== nIng || e.nSteps !== nSteps) {
          e.ing = [];
          e.steps = [];
          e.nIng = nIng;
          e.nSteps = nSteps;
          this.save();
        }
        return e;
      },
      touch(recipe) {
        let e = this.sync(recipe);
        const isNew = !e;
        if (isNew) {
          e = {
            slug: recipe.slug,
            ing: [],
            steps: [],
            photoIdx: 0,
            scroll: 0,
            nIng: (recipe.ingredients || []).length,
            nSteps: (recipe.steps || []).length,
            lastSeen: Date.now()
          };
          this.list.push(e); // ordre d'ouverture conservé : le plat, puis le dessert
          if (this.list.length > COOKING_MAX) {
            const victim = this.list.filter(x => x !== e).sort((a, b) => a.lastSeen - b.lastSeen)[0];
            this.list = this.list.filter(x => x !== victim);
          }
        }
        e.lastSeen = Date.now();
        this.save();
        return { entry: e, isNew };
      },
      remove(slug) {
        const index = this.list.findIndex(e => e.slug === slug);
        if (index < 0) return null;
        const [entry] = this.list.splice(index, 1);
        this.save();
        return { entry, index };
      },
      restore({ entry, index }) {
        if (this.get(entry.slug)) return;
        entry.lastSeen = Date.now();
        this.list.splice(Math.min(index, this.list.length), 0, entry);
        this.save();
      }
    };

    function cookingProgressLabel(r, e) {
      const nSteps = (r.steps || []).length;
      const stepsDone = e.steps.length;
      if (nSteps) {
        if (stepsDone >= nSteps) return "Toutes les étapes faites";
        if (!stepsDone && !e.ing.length) return "Pas commencée";
        return `Étape ${Math.min(stepsDone + 1, nSteps)}/${nSteps}`;
      }
      const nIng = (r.ingredients || []).filter(i => !i.startsWith("## ")).length;
      return nIng ? `${e.ing.length}/${nIng} ingr.` : "En cours";
    }

    function renderCookingBar() {
      const tabs = document.getElementById("cookingTabs");
      const activeSlug = state.activeRecipe ? state.activeRecipe.slug : null;
      const items = cooking.list
        .map(e => ({ e, r: RECIPES.find(x => x.slug === e.slug) }))
        .filter(x => x.r);
      document.body.classList.toggle("has-cooking", items.length > 0);

      tabs.innerHTML = items.map(({ e, r }) => {
        const isActive = r.slug === activeSlug;
        return `
          <button class="cooking-tab ${isActive ? "active" : ""}" type="button" role="tab"
                  aria-selected="${isActive}" data-slug="${esc(r.slug)}" title="${esc(r.title)}">
            <span class="ct-title">${esc(r.title)}</span>
            <span class="ct-progress">${esc(cookingProgressLabel(r, e))}</span>
          </button>
        `;
      }).join("");

      tabs.querySelectorAll(".cooking-tab").forEach(btn => {
        btn.addEventListener("click", () => switchToCooking(btn.dataset.slug));
      });

      const act = tabs.querySelector(".cooking-tab.active");
      if (act && (act.offsetLeft < tabs.scrollLeft || act.offsetLeft + act.offsetWidth > tabs.scrollLeft + tabs.clientWidth)) {
        tabs.scrollLeft = act.offsetLeft - 8;
      }
    }

    function saveActiveCookingView() {
      const r = state.activeRecipe;
      if (!r) return;
      const e = cooking.get(r.slug);
      if (!e) return;
      e.scroll = document.getElementById("modalBackdrop").scrollTop;
      e.photoIdx = state.activePhotoIdx;
      e.lastSeen = Date.now();
      cooking.save();
    }

    function animateModalSwitch(dir) {
      if (!dir) return;
      const m = document.getElementById("modalContent");
      m.classList.remove("slide-from-right", "slide-from-left");
      void m.offsetWidth; // relance l'animation
      m.classList.add(dir > 0 ? "slide-from-right" : "slide-from-left");
    }

    function switchToCooking(slug, dir = 0) {
      if (state.activeRecipe && state.activeRecipe.slug === slug) return;
      if (!state.activeRecipe) {
        openRecipeBySlug(slug);
        return;
      }
      if (!dir) {
        const from = cooking.list.findIndex(e => e.slug === state.activeRecipe.slug);
        const to = cooking.list.findIndex(e => e.slug === slug);
        dir = to >= from ? 1 : -1;
      }
      openRecipeBySlug(slug, false);
      // Changer de recette en cours ne doit pas empiler l'historique : "retour" referme la fiche.
      history.replaceState(null, "", "#" + slug);
      animateModalSwitch(dir);
    }

    function cycleCooking(dir) {
      if (!state.activeRecipe || cooking.list.length < 2) return;
      const idx = cooking.list.findIndex(e => e.slug === state.activeRecipe.slug);
      const n = cooking.list.length;
      const next = cooking.list[((idx < 0 ? 0 : idx) + dir + n) % n];
      if (next) switchToCooking(next.slug, dir);
    }

    function finishCooking(slug) {
      const r = RECIPES.find(x => x.slug === slug);
      const idx = cooking.list.findIndex(e => e.slug === slug);
      if (!r || idx < 0) return;
      const isOpen = state.activeRecipe && state.activeRecipe.slug === slug;
      const removed = cooking.remove(slug);
      if (isOpen) {
        const next = cooking.list[idx] || cooking.list[idx - 1];
        if (next) {
          openRecipeBySlug(next.slug, false);
          history.replaceState(null, "", "#" + next.slug);
          animateModalSwitch(1);
        } else {
          closeModal();
        }
      }
      renderCookingBar();
      renderGrid();
      showToast(`« ${r.title} » n'est plus en cours`, "Annuler", () => {
        cooking.restore(removed);
        renderCookingBar();
        renderGrid();
      });
    }

    function startAnotherRecipe() {
      closeModal();
      window.scrollTo({ top: 0 });
      const input = document.getElementById("searchInput");
      input.focus();
      input.select();
    }

    function maybeShowSwipeHint() {
      if (cooking.list.length < 2) return;
      if (!window.matchMedia("(pointer: coarse)").matches) return;
      try {
        if (localStorage.getItem(SWIPE_HINT_KEY)) return;
        localStorage.setItem(SWIPE_HINT_KEY, "1");
      } catch {
        return;
      }
      showToast("Astuce : faites glisser la fiche vers la gauche ou la droite pour passer d'une recette en cours à l'autre.", null, null, 6500);
    }

    let toastTimer = null;
    function showToast(message, actionLabel = null, onAction = null, duration = 5000) {
      const el = document.getElementById("appToast");
      el.innerHTML = `<span>${esc(message)}</span>${actionLabel ? `<button class="app-toast-action" type="button">${esc(actionLabel)}</button>` : ""}`;
      if (actionLabel) {
        el.querySelector("button").addEventListener("click", () => {
          el.classList.remove("show");
          clearTimeout(toastTimer);
          if (onAction) onAction();
        });
      }
      el.classList.add("show");
      clearTimeout(toastTimer);
      toastTimer = setTimeout(() => el.classList.remove("show"), duration);
    }

    /* ---------------- Liste de courses (service séparé, ADR-015) ----------------
       Le jeton relie cet appareil à une personne, donc à son foyer. Il ne permet que
       de lire la liste et d'y ajouter : cocher et terminer se font dans l'appli de courses. */
    const COURSES_TOKEN_KEY = "myriam_carnet_courses_v1";
    const COURSES_RETURN_KEY = "myriam_carnet_courses_retour_v1";
    const courses = {
      token: localStorage.getItem(COURSES_TOKEN_KEY) || "",
      get url() {
        const u = String(SITE_CONFIG.courses_url || "").trim().replace(/\/+$/, "");
        return /^https:\/\/[^/]+$/.test(u) || /^http:\/\/(127\.0\.0\.1|localhost):\d+$/.test(u) ? u : "";
      },
      setToken(token) {
        this.token = token;
        if (token) localStorage.setItem(COURSES_TOKEN_KEY, token);
        else localStorage.removeItem(COURSES_TOKEN_KEY);
      },
      async call(path, body = null, auth = true) {
        try {
          const res = await fetch(`${this.url}/api/${path}`, {
            method: body ? "POST" : "GET",
            headers: {
              ...(body ? { "Content-Type": "application/json" } : {}),
              ...(auth ? { Authorization: `Bearer ${this.token}` } : {})
            },
            body: body ? JSON.stringify(body) : undefined
          });
          const data = await res.json();
          if (res.status === 401) this.setToken("");
          return data;
        } catch {
          return { ok: false, error: "La liste de courses ne répond pas. Vérifie la connexion." };
        }
      },
      notLinked: { ok: false, error: "Le carnet n'est pas relié à la liste de courses sur cet appareil. Il faut ouvrir une recette et toucher « Ajouter aux courses »." },
      async addItems(labels) {
        if (!this.token) return this.notLinked;
        return this.call("items", { action: "add", items: labels.map(label => ({ label })) });
      },
      async addRecipe(r, force = false) {
        if (!this.token) return this.notLinked;
        const items = (r.ingredients || []).filter(i => !i.startsWith("## ")).map(label => ({ label }));
        if (!items.length) return { ok: false, error: "Cette fiche n'a aucun ingrédient." };
        return this.call("items", { action: "add", items, recipe: { slug: r.slug, title: r.title }, force });
      },
      showAdded(r, out) {
        if (!out.ok) return showToast(out.error);
        if (out.already_added) {
          return showToast("Cette recette est déjà dans la liste de courses", "Ajouter encore", async () => {
            this.showAdded(r, await this.addRecipe(r, true));
          }, 8000);
        }
        showToast(`${out.added} ingrédient${out.added > 1 ? "s ajoutés" : " ajouté"} aux courses`, "Annuler", async () => {
          const undone = await this.call("items", { action: "undo_batch", batch_id: out.batch_id });
          showToast(undone.ok ? "Ajout annulé" : undone.error);
        }, 8000);
      },
      // Pas encore relié : l'appli de courses renvoie ici avec un code à usage unique (#courses=...).
      startLink(r) {
        sessionStorage.setItem(COURSES_RETURN_KEY, r.slug);
        location.href = `${this.url}/#relier`;
      },
      async handleTap(r, btn) {
        if (!this.token) return this.startLink(r);
        btn.disabled = true;
        const out = await this.addRecipe(r);
        btn.disabled = false;
        if (!out.ok && !this.token) return showToast(out.error, "Relier", () => this.startLink(r), 8000);
        this.showAdded(r, out);
      },
      async finishLink(code) {
        const slug = sessionStorage.getItem(COURSES_RETURN_KEY);
        sessionStorage.removeItem(COURSES_RETURN_KEY);
        history.replaceState(null, "", location.pathname);
        if (slug) openRecipeBySlug(slug, true);
        if (!this.url) return;
        const info = await this.call("join", { token: code, preview: true }, false);
        if (!info.ok) return showToast(info.error);
        if (info.scope !== "carnet") return showToast("Ce lien est destiné à l'application de courses.");
        // Confirmation explicite : un lien reçu d'ailleurs ne doit pas détourner les courses vers un autre foyer.
        showToast(`Relier ce carnet aux courses du foyer « ${info.household.name} », au nom de ${info.me.name} ?`, "Relier", async () => {
          const joined = await this.call("join", { token: code, label: /Android|iPhone|iPad/.test(navigator.userAgent) ? "Mobile" : "Ordinateur" }, false);
          if (!joined.ok) return showToast(joined.error);
          this.setToken(joined.device_token);
          showToast("Carnet relié à la liste de courses");
        }, 60000);
      }
    };

    function norm(str) {
      return (str || "")
        .toLowerCase()
        .normalize("NFD")
        .replace(/[\u0300-\u036f]/g, "")
        .replace(/[\u2018\u2019\u02bc\u00b4`]/g, "'") // apostrophes typographiques (claviers de téléphone)
        .replace(/œ/g, "oe")
        .replace(/æ/g, "ae");
    }

    function esc(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function indexRecipes() {
      RECIPES.forEach(r => {
        r.ingredients = r.ingredients || [];
        r.steps = r.steps || [];
        r.notes = r.notes || [];
        r.tags = r.tags || [];
        r.issues = r.issues || [];
        r.source_pages = r.source_pages || [];
        r._search = norm([
          r.title,
          r.category,
          r.appliance || "",
          r.source_title || "",
          r.source_type || "",
          r.tags.join(" "),
          r.ingredients.join(" "),
          r.steps.join(" "),
          r.notes.join(" ")
        ].join(" "));
      });
    }

    function applySiteConfig(cfg) {
      if (!cfg || typeof cfg !== "object") return;
      SITE_CONFIG = { ...SITE_CONFIG, ...cfg };
      const root = document.documentElement;
      const c = SITE_CONFIG.colors || {};
      const map = {
        "--bg": c.bg,
        "--surface": c.surface,
        "--surface-soft": c.surface_soft,
        "--ink": c.ink,
        "--ink-muted": c.ink_muted,
        "--border": c.border,
        "--accent": c.accent,
        "--accent-soft": c.accent_soft
      };
      Object.entries(map).forEach(([k, v]) => {
        if (v) root.style.setProperty(k, v);
      });
      if (c.accent) {
        const metaTheme = document.getElementById("metaThemeColor");
        if (metaTheme) metaTheme.setAttribute("content", c.accent);
      }

      root.setAttribute("data-font-scale", SITE_CONFIG.font_scale || "normal");
      root.setAttribute("data-heading-style", SITE_CONFIG.heading_style || "serif");

      if (SITE_CONFIG.title) {
        document.title = SITE_CONFIG.title;
        document.getElementById("siteTitle").textContent = SITE_CONFIG.title;
      }
      if (SITE_CONFIG.welcome_tip !== undefined) {
        document.getElementById("welcomeTip").textContent = SITE_CONFIG.welcome_tip;
      }
      if (SITE_CONFIG.search_placeholder) {
        document.getElementById("searchInput").placeholder = SITE_CONFIG.search_placeholder;
      }
      if (SITE_CONFIG.assistant_name) {
        document.getElementById("assistantTitle").textContent = SITE_CONFIG.assistant_name;
      }
      const customStyle = document.getElementById("customSiteCss");
      if (customStyle) {
        customStyle.textContent = SITE_CONFIG.custom_css || "";
      }
      updateHeaderStats();
    }

    function updateHeaderStats() {
      let ok = 0, warn = 0, inc = 0;
      RECIPES.forEach(r => {
        if (r.status === "complete") ok++;
        else if (r.status === "a_verifier") warn++;
        else inc++;
      });
      const statsText = `${RECIPES.length} recettes · ${ok} complètes · ${warn} à vérifier · ${inc} incomplètes`;
      document.getElementById("headerStats").textContent =
        SITE_CONFIG.subtitle && SITE_CONFIG.subtitle.trim()
          ? `${SITE_CONFIG.subtitle.trim()} — ${statsText}`
          : statsText;
    }

    function initFilters() {
      const counts = {};
      const appliances = new Set();

      RECIPES.forEach(r => {
        counts[r.category] = (counts[r.category] || 0) + 1;
        if (r.appliance) appliances.add(r.appliance);
      });

      if (state.category !== "all" && !counts[state.category]) {
        state.category = "all";
      }

      updateHeaderStats();

      const appSelect = document.getElementById("applianceFilter");
      const prevApp = state.appliance;
      appSelect.innerHTML = `<option value="all">Tous les appareils</option>`;
      Array.from(appliances).sort().forEach(a => {
        const opt = document.createElement("option");
        opt.value = a;
        opt.textContent = a;
        appSelect.appendChild(opt);
      });
      appSelect.value = appliances.has(prevApp) ? prevApp : "all";
      state.appliance = appSelect.value;

      const pillsEl = document.getElementById("categoryPills");
      const cats = Object.entries(counts).sort((a, b) => b[1] - a[1]);
      const allCats = [["all", RECIPES.length], ...cats];

      pillsEl.innerHTML = allCats.map(([cat, cnt]) => {
        const label = cat === "all" ? "Toutes les catégories" : cat;
        return `<button class="pill ${cat === state.category ? "active" : ""}" data-cat="${esc(cat)}" type="button">
          ${esc(label)} <span class="cnt">(${cnt})</span>
        </button>`;
      }).join("");

      pillsEl.querySelectorAll(".pill").forEach(btn => {
        btn.addEventListener("click", () => {
          state.category = btn.dataset.cat;
          pillsEl.querySelectorAll(".pill").forEach(b => b.classList.toggle("active", b === btn));
          renderGrid();
        });
      });
    }

    function filteredRecipes() {
      const terms = norm(state.query).split(/\s+/).filter(Boolean);
      return RECIPES.filter(r => {
        if (state.category !== "all" && r.category !== state.category) return false;
        if (state.status !== "all" && r.status !== state.status) return false;
        if (state.appliance !== "all" && r.appliance !== state.appliance) return false;
        if (terms.length && !terms.every(t => r._search.includes(t))) return false;
        return true;
      });
    }

    function renderGrid() {
      const list = filteredRecipes();
      const grid = document.getElementById("recipeGrid");
      const empty = document.getElementById("emptyState");
      document.getElementById("resultsCount").textContent =
        `${list.length} recette${list.length > 1 ? "s" : ""} affichée${list.length > 1 ? "s" : ""}`;

      if (!list.length) {
        grid.innerHTML = "";
        empty.style.display = "block";
        return;
      }
      empty.style.display = "none";

      grid.innerHTML = list.map(r => {
        const metaBits = [];
        if (r.cook_time) metaBits.push(`Cuisson : ${esc(r.cook_time)}`);
        if (r.temperature) metaBits.push(esc(r.temperature));
        if (r.rest_time) metaBits.push(`Repos : ${esc(r.rest_time)}`);
        if (r.servings) metaBits.push(esc(r.servings));

        const ingPreview = (r.ingredients || [])
          .filter(i => !i.startsWith("## "))
          .slice(0, 5)
          .join(" · ");

        const notebookPages = (r.source_pages || []).filter(p => p.kind !== "imported");
        let pagesLabel = "ajoutée";
        if (notebookPages.length) {
          pagesLabel = notebookPages.map(p => `p.${String(p.page).padStart(2, "0")}`).join(", ");
        } else if (r.source_type === "gemini") {
          pagesLabel = "Gemini";
        } else if (r.source_type === "video") {
          pagesLabel = "vidéo";
        } else if (r.source_type === "web" || r.source_type === "pdf") {
          pagesLabel = "lien web";
        } else if (r.source_type === "photo" || r.source_type === "image" || (r.source_pages && r.source_pages.length)) {
          pagesLabel = "photo";
        }

        const isCooking = !!cooking.get(r.slug);

        return `
          <article class="card ${isCooking ? "is-cooking" : ""}" data-slug="${esc(r.slug)}" tabindex="0">
            <div class="card-top">
              <span class="cat-label">${esc(r.category)}</span>
              <span style="display:inline-flex; gap:8px; align-items:center;">
                ${isCooking ? `<span class="cooking-flag">En cuisine</span>` : ""}
                <span class="badge ${esc(r.status)}">${esc(STATUS_LABELS[r.status] || r.status)}</span>
              </span>
            </div>
            <h2>${esc(r.title)}</h2>
            ${metaBits.length ? `<div class="card-meta">${metaBits.map(m => `<span>${m}</span>`).join("")}</div>` : ""}
            <p class="card-preview">${esc(ingPreview || "Voir la fiche")}</p>
            <div class="card-footer">
              <span>${r.ingredients.filter(i => !i.startsWith("## ")).length} ingr. · ${r.steps.length} étape${r.steps.length > 1 ? "s" : ""} · ${pagesLabel}</span>
              ${r.appliance ? `<span class="appliance-tag">${esc(r.appliance)}</span>` : ""}
            </div>
          </article>
        `;
      }).join("");

      grid.querySelectorAll(".card").forEach(card => {
        const open = () => openRecipeBySlug(card.dataset.slug);
        card.addEventListener("click", open);
        card.addEventListener("keydown", e => {
          if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); }
        });
      });
    }

    function openRecipeBySlug(slug, pushHash = true) {
      const r = RECIPES.find(x => x.slug === slug);
      if (!r) return;
      const wasOpen = !!state.activeRecipe;
      if (wasOpen && state.activeRecipe.slug !== slug) saveActiveCookingView();
      const { entry, isNew } = cooking.touch(r);
      state.activeRecipe = r;
      state.activePhotoIdx = Math.min(entry.photoIdx || 0, Math.max(0, (r.source_pages || []).length - 1));
      if (pushHash && location.hash !== "#" + slug) {
        history.pushState(null, "", "#" + slug);
      }
      renderModal();
      const backdrop = document.getElementById("modalBackdrop");
      backdrop.classList.add("open");
      backdrop.scrollTop = entry.scroll || 0; // reprendre là où on en était
      document.body.style.overflow = "hidden";
      document.body.classList.add("detail-open");
      if (isNew) renderGrid();
      renderCookingBar();
      updateChatContextUI();
      maybeShowSwipeHint();
    }

    function closeModal(pushHash = true) {
      saveActiveCookingView();
      document.getElementById("modalBackdrop").classList.remove("open");
      document.body.style.overflow = "";
      document.body.classList.remove("detail-open");
      state.activeRecipe = null;
      renderCookingBar();
      if (pushHash && location.hash) {
        history.pushState(null, "", location.pathname + location.search);
      }
      updateChatContextUI();
    }

    function renderModal() {
      const r = state.activeRecipe;
      if (!r) return;
      const cookEntry = cooking.sync(r);
      const ingDone = new Set(cookEntry ? cookEntry.ing : []);
      const stepsDone = new Set(cookEntry ? cookEntry.steps : []);

      const meta = [];
      if (r.servings) meta.push(["Portions", r.servings]);
      if (r.prep_time) meta.push(["Préparation", r.prep_time]);
      if (r.cook_time) meta.push(["Cuisson", r.cook_time]);
      if (r.rest_time) meta.push(["Repos", r.rest_time]);
      if (r.temperature) meta.push(["Four", r.temperature]);
      if (r.appliance) meta.push(["Appareil", r.appliance]);

      const hasPhotos = Array.isArray(r.source_pages) && r.source_pages.length > 0;
      const activePage = hasPhotos ? (r.source_pages[state.activePhotoIdx] || r.source_pages[0]) : null;
      const allImportedPhotos = hasPhotos && r.source_pages.every(p => p.kind === "imported");

      let sourceLinkHtml = "";
      if (/^https?:\/\//i.test(r.source_url || "")) {
        let hostLabel = "";
        try {
          hostLabel = new URL(r.source_url).hostname.replace(/^www\./, "");
        } catch {
          hostLabel = "";
        }
        const isVideo = r.source_type === "video";
        const isImg = r.source_type === "image";
        const isGemini = r.source_type === "gemini";
        const ctaText = isVideo
          ? "Voir la vidéo d'origine"
          : isImg
            ? "Voir l'image d'origine"
            : isGemini
              ? "Voir la discussion Gemini"
              : "Voir la recette d'origine";
        const iconSvg = isVideo
          ? `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polygon points="5 3 19 12 5 21 5 3"></polygon></svg>`
          : `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"></path><polyline points="15 3 21 3 21 9"></polyline><line x1="10" y1="14" x2="21" y2="3"></line></svg>`;
        sourceLinkHtml = `
          <div>
            <a class="source-link-card" href="${esc(r.source_url)}" target="_blank" rel="noopener noreferrer">
              ${iconSvg}
              <span>${esc(ctaText)}</span>
              ${hostLabel ? `<span class="source-link-host">· ${esc(hostLabel)}</span>` : ""}
            </a>
          </div>
        `;
      }

      const issuesHtml = (r.issues && r.issues.length) ? `
        <div class="issues-box ${r.status === "incomplete" ? "incomplete" : ""}">
          <h3>${r.status === "incomplete" ? "Points manquants à compléter" : "Points à vérifier avec le carnet"}</h3>
          <ul>${r.issues.map(i => `<li>${esc(i)}</li>`).join("")}</ul>
          <button class="btn btn-accent-soft" type="button" id="btnReviewThis">
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path>
            </svg>
            <span>Compléter cette recette en discutant</span>
          </button>
        </div>
      ` : "";

      const ingHtml = (r.ingredients && r.ingredients.length) ? `
        <h3 class="section-title">Ingrédients</h3>
        ${courses.url ? `<button class="btn btn-accent-soft btn-courses" id="btnCourses" type="button">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="9" cy="20" r="1.5"></circle><circle cx="18" cy="20" r="1.5"></circle>
            <path d="M2 3h3l2.6 12.4h11L21 7H6"></path>
          </svg>
          <span>Ajouter aux courses</span>
        </button>` : ""}
        <ul class="ingredients-list">
          ${r.ingredients.map((item, idx) => {
            if (item.startsWith("## ")) {
              return `<li class="subhead">${esc(item.slice(3))}</li>`;
            }
            const checked = ingDone.has(idx);
            return `<li class="${checked ? "checked" : ""}">
              <input type="checkbox" id="ing-${idx}" data-iidx="${idx}" ${checked ? "checked" : ""} />
              <label for="ing-${idx}"><span>${esc(item)}</span></label>
            </li>`;
          }).join("")}
        </ul>
      ` : "";

      const stepsHtml = (r.steps && r.steps.length) ? `
        <h3 class="section-title">Préparation</h3>
        <p class="steps-hint">Touchez une étape une fois faite pour retrouver où vous en êtes.</p>
        <ol class="steps-list">
          ${r.steps.map((s, idx) => `<li data-sidx="${idx}" tabindex="0" role="checkbox" aria-checked="${stepsDone.has(idx)}">${esc(s)}</li>`).join("")}
        </ol>
      ` : `<p style="color:var(--ink-muted); font-style:italic;">Aucune étape de préparation n'est encore renseignée.</p>`;

      const notesHtml = (r.notes && r.notes.length) ? `
        <div class="notes-box">
          <strong>Notes :</strong>
          <ul style="margin:6px 0 0; padding-left:18px;">
            ${r.notes.map(n => `<li>${esc(n)}</li>`).join("")}
          </ul>
        </div>
      ` : "";

      const pageTabLabel = (p, idx) => p.kind === "imported" ? `Photo ${idx + 1}` : `Page ${p.page}`;

      const photoTabs = (hasPhotos && r.source_pages.length > 1) ? `
        <div class="photo-tabs">
          ${r.source_pages.map((p, idx) => `
            <button class="pill ${idx === state.activePhotoIdx ? "active" : ""}" data-pidx="${idx}" type="button">
              ${esc(pageTabLabel(p, idx))}
            </button>
          `).join("")}
        </div>
      ` : "";

      const photoHeading = allImportedPhotos
        ? (r.source_pages.length > 1 ? "Photos de la recette" : "Photo de la recette")
        : "Fiche manuscrite originale";
      const activeCaption = activePage
        ? (activePage.kind === "imported" ? `Photo ${state.activePhotoIdx + 1}` : `Page ${activePage.page}`)
        : "";

      const photoPanelHtml = hasPhotos ? `
        <div class="photo-panel">
          <h3 class="section-title">${esc(photoHeading)}</h3>
          ${photoTabs}
          <div class="photo-frame" id="photoFrame" title="Toucher pour agrandir">
            <img src="${esc(activePage.image)}" alt="${esc(photoHeading)} — ${esc(activeCaption)}" />
          </div>
          <div class="photo-caption">
            <span>${esc(activeCaption)}</span>
            <span>Toucher l'image pour zoomer</span>
          </div>
        </div>
      ` : "";

      document.getElementById("modalContent").innerHTML = `
        <div class="modal-header">
          <div>
            <div style="display:flex; gap:8px; align-items:center; flex-wrap:wrap;">
              <span class="cat-label">${esc(r.category)}</span>
              <span class="badge ${esc(r.status)}">${esc(STATUS_LABELS[r.status] || r.status)}</span>
            </div>
            <h2>${esc(r.title)}</h2>
          </div>
          <div class="modal-actions">
            <button class="btn btn-accent-soft" id="btnVoiceCook" type="button" title="Lancer la lecture et le guidage vocal sur cette recette">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"></path>
                <path d="M19 10v2a7 7 0 0 1-14 0v-2"></path>
                <line x1="12" y1="19" x2="12" y2="22"></line>
              </svg>
              <span>Cuisiner en vocal</span>
            </button>
            <button class="btn btn-accent-soft" id="btnEditRecipe" type="button" title="Modifier cette recette en discutant">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 20h9"></path>
                <path d="M16.5 3.5a2.121 2.121 0 0 1 3 3L7 19l-4 1 1-4L16.5 3.5z"></path>
              </svg>
              <span>Modifier</span>
            </button>
            <button class="btn" id="btnFinishCooking" type="button" title="Retirer des recettes en cours">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="20 6 9 17 4 12"></polyline>
              </svg>
              <span>Terminé</span>
            </button>
            <button class="btn" id="btnPrint" type="button" title="Imprimer cette recette">Imprimer</button>
            <button class="btn btn-close" id="btnClose" type="button" title="Fermer (la recette reste en cours)" aria-label="Fermer la fiche">&times;</button>
          </div>
        </div>
        <div class="modal-body ${hasPhotos ? "" : "single-col"}">
          <div>
            ${meta.length ? `<div class="meta-strip">${meta.map(([k, v]) => `<div class="meta-chip"><strong>${esc(k)} :</strong>${esc(v)}</div>`).join("")}</div>` : ""}
            ${sourceLinkHtml}
            ${issuesHtml}
            ${ingHtml}
            ${stepsHtml}
            <button class="btn btn-finish-bottom" id="btnFinishCookingBottom" type="button">
              <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <polyline points="20 6 9 17 4 12"></polyline>
              </svg>
              <span>Recette terminée</span>
            </button>
            ${notesHtml}
            ${r.tags && r.tags.length ? `<div class="tags-row">${r.tags.map(t => `<span class="tag">#${esc(t)}</span>`).join("")}</div>` : ""}
          </div>
          ${photoPanelHtml}
        </div>
      `;

      document.getElementById("btnClose").addEventListener("click", () => closeModal());
      document.getElementById("btnPrint").addEventListener("click", () => window.print());
      document.getElementById("btnFinishCooking").addEventListener("click", () => finishCooking(r.slug));
      document.getElementById("btnFinishCookingBottom").addEventListener("click", () => finishCooking(r.slug));
      document.getElementById("btnVoiceCook").addEventListener("click", () => voiceLive.startForRecipe(r));
      document.getElementById("btnEditRecipe").addEventListener("click", () => {
        openChat();
        document.getElementById("chatInput").focus();
      });

      const btnCourses = document.getElementById("btnCourses");
      if (btnCourses) btnCourses.addEventListener("click", () => courses.handleTap(r, btnCourses));

      const btnReviewThis = document.getElementById("btnReviewThis");
      if (btnReviewThis) {
        btnReviewThis.addEventListener("click", () => {
          openChat(`Aidons-nous pour compléter ou vérifier la recette « ${r.title} » : pose-moi les questions simplement.`);
        });
      }

      document.querySelectorAll(".ingredients-list input[type='checkbox']").forEach(cb => {
        cb.addEventListener("change", () => {
          cb.closest("li").classList.toggle("checked", cb.checked);
          const e = cooking.get(r.slug);
          if (e) {
            const i = Number(cb.dataset.iidx);
            e.ing = cb.checked ? [...new Set([...e.ing, i])] : e.ing.filter(x => x !== i);
            cooking.save();
            renderCookingBar();
          }
        });
      });

      const refreshSteps = () => {
        const e = cooking.get(r.slug);
        const done = new Set(e ? e.steps : []);
        const items = [...document.querySelectorAll(".steps-list li")];
        const current = done.size ? items.find(li => !done.has(Number(li.dataset.sidx))) : null;
        items.forEach(li => {
          const isDone = done.has(Number(li.dataset.sidx));
          li.classList.toggle("done", isDone);
          li.classList.toggle("current", li === current);
          li.setAttribute("aria-checked", String(isDone));
        });
      };
      document.querySelectorAll(".steps-list li").forEach(li => {
        const toggle = () => {
          const e = cooking.get(r.slug);
          if (!e) return;
          const i = Number(li.dataset.sidx);
          e.steps = e.steps.includes(i) ? e.steps.filter(x => x !== i) : [...e.steps, i];
          cooking.save();
          refreshSteps();
          renderCookingBar();
        };
        li.addEventListener("click", toggle);
        li.addEventListener("keydown", ev => {
          if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); toggle(); }
        });
      });
      refreshSteps();

      document.querySelectorAll(".photo-tabs .pill").forEach(btn => {
        btn.addEventListener("click", () => {
          state.activePhotoIdx = Number(btn.dataset.pidx);
          saveActiveCookingView();
          renderModal();
        });
      });

      const pf = document.getElementById("photoFrame");
      if (pf && activePage) {
        pf.addEventListener("click", () => {
          const lb = document.getElementById("lightbox");
          lb.innerHTML = `<img src="${esc(activePage.image)}" alt="Photo manuscrite agrandie page ${activePage.page}" />`;
          lb.classList.add("open");
        });
      }
    }

    /* ---------------- Live State Sync & Updates ---------------- */
    function applyFreshData({ recipes, siteConfig, canUndo, focusRecipeSlug }) {
      if (Array.isArray(recipes)) {
        RECIPES = recipes;
        cooking.prune();
        indexRecipes();
        initFilters();
        renderGrid();
        const targetSlug = focusRecipeSlug || (state.activeRecipe && state.activeRecipe.slug);
        if (targetSlug) {
          const updatedActive = RECIPES.find(x => x.slug === targetSlug);
          if (updatedActive) {
            if (focusRecipeSlug && (!state.activeRecipe || state.activeRecipe.slug !== focusRecipeSlug)) {
              openRecipeBySlug(focusRecipeSlug, true);
            } else if (state.activeRecipe) {
              state.activeRecipe = updatedActive;
              renderModal();
            }
          } else if (state.activeRecipe) {
            closeModal();
          }
        }
      }
      if (Array.isArray(recipes)) renderCookingBar();
      if (siteConfig) {
        const hadCourses = courses.url;
        applySiteConfig(siteConfig);
        if (state.activeRecipe && courses.url !== hadCourses) renderModal();
      }
      if (typeof canUndo === "boolean") {
        state.canUndo = canUndo;
        document.getElementById("undoBtn").classList.toggle("visible", canUndo);
      }
    }

    async function syncLiveState() {
      if (location.protocol === "file:") return;
      try {
        const res = await fetch("/api/state", { cache: "no-store" });
        if (!res.ok) return;
        const data = await res.json();
        if (data && data.ok) {
          applyFreshData({
            recipes: data.recipes,
            siteConfig: data.siteConfig,
            canUndo: data.canUndo
          });
        }
      } catch {
        // Silent offline or static-only hosting (e.g. GitHub Pages fallback)
      }
    }

    /* ---------------- Assistant Chat UI ---------------- */
    function updateChatContextUI() {
      const ctxEl = document.getElementById("chatContextLabel");
      const promptsEl = document.getElementById("quickPrompts");
      if (state.activeRecipe) {
        ctxEl.textContent = `Recette ouverte : ${state.activeRecipe.title}`;
      } else {
        ctxEl.textContent = "Tout le carnet & apparence du site";
      }

      const suggestions = state.activeRecipe
        ? [
            { label: "Vérifier cette recette", prompt: `Quels sont les points à vérifier sur « ${state.activeRecipe.title} » ?` },
            { label: "Recette suivante à revoir", prompt: "Montre-moi la prochaine recette incomplète ou à vérifier." },
            { label: "Ajouter photo ou lien", action: "toggle_import" }
          ]
        : [
            { label: "Exporter depuis Gemini / photo / lien", action: "toggle_import" },
            { label: "Revoir une recette à compléter", prompt: "On regarde ensemble la prochaine recette incomplète ?" },
            { label: "Personnaliser le site", prompt: "Je voudrais changer les couleurs ou la présentation du site." }
          ];

      promptsEl.innerHTML = suggestions
        .map(s => `<button type="button" class="quick-chip" data-action="${esc(s.action || "")}" data-prompt="${esc(s.prompt || "")}">${esc(s.label)}</button>`)
        .join("");

      promptsEl.querySelectorAll(".quick-chip").forEach(btn => {
        btn.addEventListener("click", () => {
          if (btn.dataset.action === "toggle_import") {
            toggleImportTray(true);
          } else if (btn.dataset.prompt) {
            sendChatMessage(btn.dataset.prompt);
          }
        });
      });
    }

    function toggleImportTray(forceState = null) {
      state.importTrayOpen = typeof forceState === "boolean" ? forceState : !state.importTrayOpen;
      document.getElementById("importTray").classList.toggle("visible", state.importTrayOpen);
      document.getElementById("linkBtn").classList.toggle("active-tray", state.importTrayOpen);
      if (state.importTrayOpen && window.innerWidth > 640) {
        setTimeout(() => document.getElementById("urlImportInput").focus(), 60);
      }
    }

    function ensureWelcomeMessage() {
      if (state.history.length > 0) return;
      const inc = RECIPES.filter(r => r.status === "incomplete").length;
      const ver = RECIPES.filter(r => r.status === "a_verifier").length;
      const greeting =
        `Bonjour Myriam ! Dis-moi simplement ce que tu veux faire :\n` +
        `• importer une recette cherchée sur Gemini (touche « Copier » dans Gemini puis « Coller depuis Gemini » ici, ou partage le lien),\n` +
        `• ajouter une recette depuis une photo ou un lien (site de cuisine, YouTube, TikTok, Instagram),\n` +
        `• compléter ou corriger une recette (il reste ${inc} recettes incomplètes et ${ver} à vérifier),\n` +
        `• ou changer les couleurs, la taille d'écriture et le titre du site.`;
      appendMessageUI("assistant", greeting, false);
    }

    function appendMessageUI(role, text, saveHistory = true, thumbUrls = null) {
      const box = document.getElementById("chatMessages");
      const div = document.createElement("div");
      div.className = `msg ${role}`;
      const thumbs = Array.isArray(thumbUrls) ? thumbUrls : (thumbUrls ? [thumbUrls] : []);
      if (thumbs.length) {
        const row = document.createElement("div");
        row.className = "chat-thumbs-row";
        thumbs.forEach(url => {
          const img = document.createElement("img");
          img.src = url;
          img.alt = "Photo jointe";
          img.className = "chat-thumb";
          row.appendChild(img);
        });
        div.appendChild(row);
      }
      if (text) {
        const span = document.createElement("span");
        span.textContent = text;
        div.appendChild(span);
      }
      box.appendChild(div);
      box.scrollTop = box.scrollHeight;

      if (saveHistory && (role === "user" || role === "assistant")) {
        state.history.push({ role, text, hasImage: thumbs.length > 0 });
      }
      return div;
    }

    function refreshAuthGateUI() {
      const hasPin = Boolean(state.pin);
      document.getElementById("pinGate").style.display = hasPin ? "none" : "flex";
      document.getElementById("chatActiveView").style.display = hasPin ? "flex" : "none";
      if (hasPin) {
        ensureWelcomeMessage();
        updateChatContextUI();
      }
    }

    function openChat(autoPrompt = null, showImportTray = false) {
      state.chatOpen = true;
      document.getElementById("chatDrawer").classList.add("open");
      document.getElementById("chatFab").style.display = "none";
      refreshAuthGateUI();
      if (showImportTray) {
        if (state.pin) {
          toggleImportTray(true);
        } else {
          state.pendingOpenImportTray = true;
        }
      }
      if (autoPrompt && state.pin) {
        sendChatMessage(autoPrompt);
      } else if (!state.pin) {
        state.pendingAutoPrompt = autoPrompt || null;
        setTimeout(() => document.getElementById("pinInput").focus(), 100);
      }
    }

    function closeChat() {
      state.chatOpen = false;
      document.getElementById("chatDrawer").classList.remove("open");
      document.getElementById("chatFab").style.display = "inline-flex";
    }

    async function sendChatMessage(overrideText = null) {
      if (state.chatBusy) return;
      const input = document.getElementById("chatInput");
      const text = (overrideText !== null ? overrideText : input.value).trim();
      const imagesPayload = state.pendingImages.slice();

      if (!text && imagesPayload.length === 0) return;

      if (overrideText === null) {
        input.value = "";
        input.style.height = "auto";
      }
      clearPendingPhoto();
      if (state.importTrayOpen) {
        toggleImportTray(false);
      }

      const priorHistory = state.history.slice(-16);
      appendMessageUI(
        "user",
        text,
        true,
        imagesPayload.map(img => img.previewUrl)
      );

      state.chatBusy = true;
      document.getElementById("sendBtn").disabled = true;

      const isGeminiTextExport = text.startsWith("Ajoute cette recette issue de Gemini");
      const isGeminiUrl = !isGeminiTextExport && /https?:\/\/(?:www\.)?(?:gemini\.google\.com|g\.co\/gemini)\//i.test(text);
      const hasUrl = !isGeminiTextExport && /https?:\/\/\S+/i.test(text);
      const box = document.getElementById("chatMessages");
      const loader = document.createElement("div");
      loader.className = "msg assistant typing-status";
      loader.textContent = isGeminiUrl
        ? "Lecture de ta discussion Gemini en cours…"
        : isGeminiTextExport
          ? "Enregistrement de ta recette Gemini dans le carnet…"
          : hasUrl
            ? "Lecture du lien en cours (page, image ou vidéo)…"
            : imagesPayload.length > 0
              ? "Lecture de la photo en cours…"
              : "L'assistant réfléchit…";
      box.appendChild(loader);
      box.scrollTop = box.scrollHeight;

      try {
        const cleanImages = imagesPayload.map(img => ({
          mimeType: img.mimeType,
          dataBase64: img.dataBase64
        }));
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Edit-Pin": state.pin
          },
          body: JSON.stringify({
            message: text,
            history: priorHistory,
            activeRecipeSlug: state.activeRecipe ? state.activeRecipe.slug : null,
            coursesToken: courses.token,
            images: cleanImages,
            image: cleanImages[0] || null
          })
        });

        const data = await res.json();
        loader.remove();

        if (res.status === 401 || data.authError) {
          state.pin = "";
          localStorage.removeItem(PIN_STORAGE_KEY);
          document.getElementById("pinError").textContent = data.error || "Code incorrect.";
          refreshAuthGateUI();
          return;
        }

        if (!res.ok || !data.ok) {
          appendMessageUI(
            "assistant",
            data.error || "Le service de discussion n'est pas joignable pour le moment.",
            false
          );
          return;
        }

        if (data.updated) {
          applyFreshData({
            recipes: data.recipes,
            siteConfig: data.siteConfig,
            canUndo: data.canUndo,
            focusRecipeSlug: data.focusRecipeSlug
          });
          appendMessageUI("status-note", data.summary ? `Enregistré : ${data.summary}` : "Modifications enregistrées", false);
        } else if (data.focusRecipeSlug && (!state.activeRecipe || state.activeRecipe.slug !== data.focusRecipeSlug)) {
          openRecipeBySlug(data.focusRecipeSlug, true);
        }

        appendMessageUI("assistant", data.reply, true);
      } catch {
        loader.remove();
        appendMessageUI(
          "assistant",
          "Impossible de contacter l'assistant (vérifie ta connexion internet).",
          false
        );
      } finally {
        state.chatBusy = false;
        document.getElementById("sendBtn").disabled = false;
      }
    }

    async function handleUndo() {
      if (state.chatBusy || !state.pin) return;
      state.chatBusy = true;
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            "X-Edit-Pin": state.pin
          },
          body: JSON.stringify({ action: "undo" })
        });
        const data = await res.json();
        if (data.ok) {
          if (data.updated) {
            applyFreshData({
              recipes: data.recipes,
              siteConfig: data.siteConfig,
              canUndo: data.canUndo
            });
            appendMessageUI("status-note", "Dernière modification annulée", false);
          }
          if (data.reply) appendMessageUI("assistant", data.reply, true);
        }
      } catch {
        appendMessageUI("assistant", "Impossible d'annuler pour l'instant.", false);
      } finally {
        state.chatBusy = false;
      }
    }

    /* ---------------- Image Compression (max 1600px JPEG) ---------------- */
    function compressImageFile(file) {
      return new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onerror = () => reject(new Error("Lecture image impossible"));
        reader.onload = () => {
          const img = new Image();
          img.onerror = () => reject(new Error("Format image non supporté"));
          img.onload = () => {
            const maxSide = 1600;
            let w = img.width;
            let h = img.height;
            if (w > maxSide || h > maxSide) {
              if (w >= h) {
                h = Math.round((h * maxSide) / w);
                w = maxSide;
              } else {
                w = Math.round((w * maxSide) / h);
                h = maxSide;
              }
            }
            const canvas = document.createElement("canvas");
            canvas.width = w;
            canvas.height = h;
            const ctx = canvas.getContext("2d");
            ctx.drawImage(img, 0, 0, w, h);
            const dataUrl = canvas.toDataURL("image/jpeg", 0.82);
            const base64 = dataUrl.split(",")[1];
            resolve({
              mimeType: "image/jpeg",
              dataBase64: base64,
              previewUrl: dataUrl
            });
          };
          img.src = reader.result;
        };
        reader.readAsDataURL(file);
      });
    }

    function renderPendingPhotos() {
      const slot = document.getElementById("photoPreviewSlot");
      const bar = document.getElementById("photoPreviewBar");
      slot.innerHTML = "";
      if (state.pendingImages.length === 0) {
        bar.classList.remove("visible");
        return;
      }
      bar.classList.add("visible");

      state.pendingImages.forEach((imgObj, idx) => {
        const item = document.createElement("div");
        item.className = "preview-item";
        const thumb = document.createElement("img");
        thumb.src = imgObj.previewUrl;
        thumb.alt = `Photo ${idx + 1}`;
        const rm = document.createElement("button");
        rm.type = "button";
        rm.className = "preview-remove";
        rm.setAttribute("aria-label", `Retirer la photo ${idx + 1}`);
        rm.textContent = "×";
        rm.addEventListener("click", () => {
          state.pendingImages.splice(idx, 1);
          renderPendingPhotos();
        });
        item.appendChild(thumb);
        item.appendChild(rm);
        slot.appendChild(item);
      });

      if (state.pendingImages.length < MAX_PENDING_PHOTOS) {
        const addBtn = document.createElement("button");
        addBtn.type = "button";
        addBtn.className = "preview-add-more";
        addBtn.textContent = "+ Page";
        addBtn.title = "Ajouter une autre photo (ex: verso ou page suivante)";
        addBtn.addEventListener("click", () => document.getElementById("photoInput").click());
        slot.appendChild(addBtn);
      }
    }

    function clearPendingPhoto() {
      state.pendingImages = [];
      document.getElementById("photoInput").value = "";
      renderPendingPhotos();
    }

    /* ---------------- Voice Dictation (Web Speech API) ---------------- */
    let recognition = null;
    let isRecording = false;
    const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;

    function toggleVoiceDictation() {
      const micBtn = document.getElementById("micBtn");
      const chatInput = document.getElementById("chatInput");

      if (!SpeechRec) {
        appendMessageUI(
          "assistant",
          "Sur cet appareil, touche simplement la petite icône micro directement sur le clavier de ton téléphone pour dicter.",
          false
        );
        chatInput.focus();
        return;
      }

      if (isRecording && recognition) {
        recognition.stop();
        return;
      }

      recognition = new SpeechRec();
      recognition.lang = "fr-FR";
      recognition.interimResults = false;
      recognition.maxAlternatives = 1;

      recognition.onstart = () => {
        isRecording = true;
        micBtn.classList.add("recording");
      };

      recognition.onresult = (event) => {
        const transcript = event.results[0]?.[0]?.transcript || "";
        if (transcript) {
          chatInput.value = (chatInput.value ? chatInput.value.trim() + " " : "") + transcript;
          chatInput.dispatchEvent(new Event("input"));
          chatInput.focus();
        }
      };

      recognition.onerror = () => {
        isRecording = false;
        micBtn.classList.remove("recording");
      };

      recognition.onend = () => {
        isRecording = false;
        micBtn.classList.remove("recording");
      };

      recognition.start();
    }

    /* ---------------- Event Bindings ---------------- */
    const searchInput = document.getElementById("searchInput");
    const clearSearch = document.getElementById("clearSearch");

    searchInput.addEventListener("input", () => {
      state.query = searchInput.value;
      clearSearch.style.display = state.query ? "block" : "none";
      renderGrid();
    });

    // Les résultats sont filtrés en direct : valider referme le clavier du téléphone
    // et amène aux résultats s'ils sont repoussés en bas d'écran par les filtres
    document.getElementById("searchForm").addEventListener("submit", e => {
      e.preventDefault();
      searchInput.blur();
      const results = document.querySelector(".results-meta");
      if (state.query.trim() && results.getBoundingClientRect().top > window.innerHeight / 2) {
        const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
        results.scrollIntoView({ behavior: reduced ? "auto" : "smooth", block: "start" });
      }
    });

    // Faire défiler la page au doigt referme aussi le clavier (sauf geste dans le champ lui-même)
    document.addEventListener("touchmove", e => {
      if (document.activeElement === searchInput && !e.target.closest("#searchForm")) searchInput.blur();
    }, { passive: true });

    clearSearch.addEventListener("click", () => {
      searchInput.value = "";
      state.query = "";
      clearSearch.style.display = "none";
      renderGrid();
      searchInput.focus();
    });

    document.getElementById("statusFilter").addEventListener("change", e => {
      state.status = e.target.value;
      renderGrid();
    });

    document.getElementById("applianceFilter").addEventListener("change", e => {
      state.appliance = e.target.value;
      renderGrid();
    });

    document.getElementById("modalBackdrop").addEventListener("click", e => {
      if (e.target.id === "modalBackdrop") closeModal();
    });

    document.getElementById("lightbox").addEventListener("click", () => {
      const lb = document.getElementById("lightbox");
      lb.classList.remove("open");
      lb.innerHTML = "";
    });

    document.getElementById("chatFab").addEventListener("click", () => openChat());
    document.getElementById("headerChatBtn").addEventListener("click", () => openChat());
    document.getElementById("headerAddBtn").addEventListener("click", () => {
      if (state.activeRecipe) closeModal();
      openChat(null, true);
    });
    document.getElementById("chatCloseBtn").addEventListener("click", () => closeChat());
    document.getElementById("undoBtn").addEventListener("click", () => handleUndo());
    document.getElementById("micBtn").addEventListener("click", () => toggleVoiceDictation());
    document.getElementById("linkBtn").addEventListener("click", () => toggleImportTray());
    document.getElementById("closeImportTrayBtn").addEventListener("click", () => toggleImportTray(false));

    document.getElementById("photoBtn").addEventListener("click", () => {
      document.getElementById("photoInput").click();
    });
    document.getElementById("trayPhotoBtn").addEventListener("click", () => {
      document.getElementById("photoInput").click();
    });

    document.getElementById("photoInput").addEventListener("change", async (e) => {
      const files = Array.from(e.target.files || []);
      if (!files.length) return;
      const remaining = MAX_PENDING_PHOTOS - state.pendingImages.length;
      if (remaining <= 0) {
        appendMessageUI("assistant", "Tu peux envoyer jusqu'à 4 photos à la fois.", false);
        e.target.value = "";
        return;
      }
      try {
        for (const file of files.slice(0, remaining)) {
          const compressed = await compressImageFile(file);
          state.pendingImages.push(compressed);
        }
        e.target.value = "";
        renderPendingPhotos();
        if (state.importTrayOpen) toggleImportTray(false);
        document.getElementById("chatInput").focus();
      } catch {
        appendMessageUI("assistant", "Je n'ai pas réussi à lire cette photo, essaie avec une autre.", false);
      }
    });

    function buildImportPromptFromPayload({ text = "", title = "", url = "" } = {}) {
      let cleanText = String(text || "").trim();
      const cleanTitle = String(title || "").trim();
      let cleanUrl = String(url || "").trim();

      if (!cleanUrl && cleanText && !/\s/.test(cleanText) && /^(?:[\w-]+\.)+[a-z]{2,}\/\S+/i.test(cleanText)) {
        cleanText = "https://" + cleanText;
      }

      if (cleanUrl && !cleanText) {
        return `Ajoute la recette depuis ce lien : ${cleanUrl}`;
      }

      const candidateForUrl = cleanUrl || cleanText;
      const rawUrlMatch = candidateForUrl.match(/https?:\/\/\S+/i)?.[0] || "";
      const strippedUrl = rawUrlMatch.replace(/[)>.,;!?'"»]+$/, "");
      if (strippedUrl) {
        const textWithoutUrl = cleanText.replace(rawUrlMatch, "").trim();
        const lineCount = textWithoutUrl ? textWithoutUrl.split(/\r?\n/).filter(Boolean).length : 0;
        // Pure link or short share sentence (e.g. "Regarde cette discussion Gemini https://g.co/gemini/share/...")
        if (textWithoutUrl.length < 160 && lineCount <= 2) {
          return `Ajoute la recette depuis ce lien : ${strippedUrl}`;
        }
      }

      const combined = [cleanTitle, cleanText].filter(Boolean).join("\n\n").trim();
      if (!combined) return "";
      return `Ajoute cette recette issue de Gemini dans le carnet :\n\n${combined}`;
    }

    function submitImportedTextOrUrl(rawValue) {
      const prompt = buildImportPromptFromPayload({ text: rawValue });
      if (!prompt) return false;
      const urlInput = document.getElementById("urlImportInput");
      urlInput.value = "";
      urlInput.style.height = "auto";
      toggleImportTray(false);
      sendChatMessage(prompt);
      return true;
    }

    document.getElementById("trayPasteBtn").addEventListener("click", async () => {
      const urlInput = document.getElementById("urlImportInput");
      if (!navigator.clipboard || typeof navigator.clipboard.readText !== "function") {
        urlInput.focus();
        showToast("Maintiens le doigt dans la case puis touche « Coller ».");
        return;
      }
      try {
        const clipText = (await navigator.clipboard.readText()) || "";
        if (!clipText.trim()) {
          urlInput.focus();
          showToast("Rien à coller : touche d'abord « Copier » sous la recette dans Gemini.");
          return;
        }
        submitImportedTextOrUrl(clipText);
      } catch {
        urlInput.focus();
        showToast("Maintiens le doigt dans la case ci-dessous puis touche « Coller ».");
      }
    });

    const urlImportInputEl = document.getElementById("urlImportInput");
    urlImportInputEl.addEventListener("input", () => {
      urlImportInputEl.style.height = "auto";
      urlImportInputEl.style.height = Math.min(urlImportInputEl.scrollHeight, 112) + "px";
    });
    urlImportInputEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && !/\n/.test(urlImportInputEl.value) && window.innerWidth > 640) {
        e.preventDefault();
        submitImportedTextOrUrl(urlImportInputEl.value);
      }
    });

    document.getElementById("urlImportForm").addEventListener("submit", (e) => {
      e.preventDefault();
      submitImportedTextOrUrl(urlImportInputEl.value);
    });

    document.getElementById("removePhotoBtn").addEventListener("click", () => clearPendingPhoto());

    const chatInputEl = document.getElementById("chatInput");
    chatInputEl.addEventListener("input", () => {
      chatInputEl.style.height = "auto";
      chatInputEl.style.height = Math.min(chatInputEl.scrollHeight, 110) + "px";
    });

    chatInputEl.addEventListener("keydown", (e) => {
      if (e.key === "Enter" && !e.shiftKey && window.innerWidth > 640) {
        e.preventDefault();
        sendChatMessage();
      }
    });

    document.getElementById("chatForm").addEventListener("submit", (e) => {
      e.preventDefault();
      sendChatMessage();
    });

    document.getElementById("pinForm").addEventListener("submit", async (e) => {
      e.preventDefault();
      const candidate = document.getElementById("pinInput").value.trim();
      const errEl = document.getElementById("pinError");
      const btn = document.getElementById("pinSubmitBtn");
      if (!candidate) return;
      errEl.textContent = "";
      btn.disabled = true;
      try {
        const res = await fetch("/api/chat", {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-Edit-Pin": candidate },
          body: JSON.stringify({ action: "verify_pin" })
        });
        const data = await res.json();
        if (res.ok && data.ok) {
          state.pin = candidate;
          localStorage.setItem(PIN_STORAGE_KEY, candidate);
          document.getElementById("pinInput").value = "";
          refreshAuthGateUI();
          if (state.pendingOpenImportTray) {
            state.pendingOpenImportTray = false;
            toggleImportTray(true);
          }
          if (state.pendingAutoPrompt) {
            const p = state.pendingAutoPrompt;
            state.pendingAutoPrompt = null;
            sendChatMessage(p);
          }
        } else {
          errEl.textContent = data.error || "Code incorrect.";
        }
      } catch {
        errEl.textContent = "Serveur non connecté (ouvre le site sur ton lien Vercel).";
      } finally {
        btn.disabled = false;
      }
    });

    document.addEventListener("keydown", e => {
      if (e.key === "Escape") {
        const lb = document.getElementById("lightbox");
        if (lb.classList.contains("open")) {
          lb.classList.remove("open");
        } else if (state.activeRecipe) {
          closeModal();
        } else if (state.chatOpen) {
          closeChat();
        }
      }
      if ((e.key === "ArrowLeft" || e.key === "ArrowRight") && state.activeRecipe
          && !e.altKey && !e.ctrlKey && !e.metaKey
          && !document.getElementById("lightbox").classList.contains("open")
          && !e.target.closest("input[type='text'], input[type='url'], input[type='password'], textarea, select")) {
        cycleCooking(e.key === "ArrowRight" ? 1 : -1);
      }
    });

    // Swipe horizontal sur la fiche : passer d'une recette en cours à l'autre
    (function initCookingSwipe() {
      const backdrop = document.getElementById("modalBackdrop");
      let start = null;
      backdrop.addEventListener("touchstart", ev => {
        if (ev.touches.length !== 1 || cooking.list.length < 2) { start = null; return; }
        const t = ev.touches[0];
        start = { x: t.clientX, y: t.clientY, time: Date.now() };
      }, { passive: true });
      backdrop.addEventListener("touchend", ev => {
        if (!start) return;
        const t = ev.changedTouches[0];
        const dx = t.clientX - start.x;
        const dy = t.clientY - start.y;
        const dt = Date.now() - start.time;
        start = null;
        if (Math.abs(dx) > 70 && Math.abs(dx) > Math.abs(dy) * 1.8 && dt < 700) {
          cycleCooking(dx < 0 ? 1 : -1);
        }
      }, { passive: true });
    })();

    document.getElementById("cookingAddBtn").addEventListener("click", startAnotherRecipe);

    window.addEventListener("popstate", () => {
      const slug = location.hash.replace(/^#/, "");
      if (slug.startsWith("courses=")) courses.finishLink(slug.slice(8));
      else if (slug) openRecipeBySlug(slug, false);
      else closeModal(false);
    });

    // Boot
    cooking.load();
    cooking.prune();
    indexRecipes();
    applySiteConfig(SITE_CONFIG);
    initFilters();
    renderGrid();
    renderCookingBar();
    updateChatContextUI();

    if (location.hash.startsWith("#courses=")) {
      courses.finishLink(location.hash.slice(9));
    } else if (location.hash) {
      openRecipeBySlug(location.hash.replace(/^#/, ""), false);
    }

    // Handle Android/PWA Share Target:
    // - Primary: POST /share-target stored in Cache Storage by sw.js -> ?shared=1 (unlimited text + up to 4 images)
    // - Fallback: GET /?share_url=...&share_text=... (cold SW fallback or legacy install)
    (async function handleIncomingShare() {
      if (!location.search) return;
      const params = new URLSearchParams(location.search);
      const isSwPostShare = params.get("shared") === "1";
      let sharedUrl = params.get("share_url") || "";
      let sharedText = params.get("share_text") || "";
      let sharedTitle = params.get("share_title") || "";

      if (!isSwPostShare && !sharedUrl && !sharedText && !sharedTitle) return;

      const cleanPath = location.pathname + (location.hash || "");
      history.replaceState(null, "", cleanPath);

      let attachedSharedPhotos = 0;

      if (isSwPostShare && "caches" in window) {
        const SHARE_CACHE_NAME = "recettes-myriam-share-inbox-v1";
        try {
          const baseDir = new URL("./", location.href).toString();
          const shareCache = await caches.open(SHARE_CACHE_NAME);
          const metaRes = await shareCache.match(new URL("__shared_payload__.json", baseDir).toString());
          if (metaRes) {
            const payload = await metaRes.json();
            sharedTitle = payload.title || "";
            sharedText = payload.text || "";
            sharedUrl = payload.url || "";
            const fileCount = Math.min(MAX_PENDING_PHOTOS, Number(payload.fileCount || 0));
            for (let i = 0; i < fileCount; i++) {
              const fRes = await shareCache.match(new URL(`__shared_file_${i}__`, baseDir).toString());
              if (!fRes) continue;
              const blob = await fRes.blob();
              const compressed = await compressImageFile(blob);
              state.pendingImages.push(compressed);
              attachedSharedPhotos++;
            }
            if (attachedSharedPhotos > 0) {
              renderPendingPhotos();
            }
          }
        } catch {
          // Ignore cache read error
        } finally {
          caches.delete(SHARE_CACHE_NAME).catch(() => {});
        }
      }

      const prompt = buildImportPromptFromPayload({
        text: sharedText,
        title: sharedTitle,
        url: sharedUrl
      });

      if (prompt) {
        openChat(prompt);
      } else if (attachedSharedPhotos > 0) {
        openChat(
          attachedSharedPhotos > 1
            ? `Voici ${attachedSharedPhotos} captures d'écran ou photos d'une recette à ajouter dans le carnet.`
            : "Voici une capture d'écran ou photo d'une recette à ajouter dans le carnet."
        );
      }
    })();

    // === Assistant vocal Gemini Live (WebRTC + bascule WebSocket auto) ===
    const voiceLive = (() => {
      const VOICE_KEY = "myriam_live_voice_v1";
      const IDLE_MS = 3 * 60 * 1000;
      const API_BASE = "https://generativelanguage.googleapis.com/v1beta";
      const WS_URL = "wss://generativelanguage.googleapis.com/v1beta/interactions/live";

      const v = {
        mode: "stopped", // "stopped" | "connecting" | "active" | "paused" | "pin"
        transport: "",
        interactionId: null,
        authToken: null,
        voice: localStorage.getItem(VOICE_KEY) || "Aoede",
        localStream: null,
        pc: null,
        dc: null,
        ws: null,
        wsMicSource: null,
        wsMicProc: null,
        wsMicZero: null,
        wsSources: [],
        wsNextPlay: 0,
        audioCtx: null,
        wakeLock: null,
        lastActivityAt: 0,
        reconnecting: false,
        intentionalClose: false,
        transcripts: new Map(),
        timers: [],
        nextTimerId: 1,
        pendingRecipe: null,
      };

      const dock = document.getElementById("voiceDock");
      const statusText = document.getElementById("vdStatusText");
      const transcriptEl = document.getElementById("vdTranscript");
      const voiceSel = document.getElementById("vdVoiceSelect");
      const pauseBtn = document.getElementById("vdPauseBtn");
      const stopBtn = document.getElementById("vdStopBtn");
      const resumeBtn = document.getElementById("vdResumeBtn");
      const timersEl = document.getElementById("vdTimers");
      const remoteAudio = document.getElementById("vdRemoteAudio");
      const pinForm = document.getElementById("vdPinForm");
      const pinInput = document.getElementById("vdPinInput");
      const pinSubmit = document.getElementById("vdPinSubmit");
      const headerVoiceBtn = document.getElementById("headerVoiceBtn");
      const searchVoiceBtn = document.getElementById("searchVoiceBtn");

      if (voiceSel) voiceSel.value = v.voice;

      function touch() { v.lastActivityAt = Date.now(); }

      function setDockState(label, variant = "") {
        statusText.textContent = label;
        dock.className = `voice-dock open${variant ? " " + variant : ""}`;
        document.body.classList.add("has-voice-dock");
        if (searchVoiceBtn) searchVoiceBtn.classList.toggle("active", v.mode === "active");
      }

      function updateButtons() {
        const isPaused = v.mode === "paused";
        const isActive = v.mode === "active";
        pauseBtn.hidden = v.mode === "pin";
        pauseBtn.disabled = v.mode === "connecting";
        pauseBtn.textContent = isPaused ? "Reprendre" : "Pause";
        resumeBtn.hidden = !isPaused;
        voiceSel.disabled = v.mode === "connecting";
        pinForm.hidden = v.mode !== "pin";
        if (searchVoiceBtn) searchVoiceBtn.classList.toggle("active", isActive);
      }

      function ensureAudioCtx() {
        const Ctx = window.AudioContext || window.webkitAudioContext;
        if (!Ctx) return null;
        if (!v.audioCtx) v.audioCtx = new Ctx();
        if (v.audioCtx.state === "suspended") v.audioCtx.resume().catch(() => {});
        return v.audioCtx;
      }

      function playChime() {
        const ctx = ensureAudioCtx();
        if (!ctx) return;
        const now = ctx.currentTime;
        [523.25, 659.25, 783.99, 1046.5].forEach((freq, i) => {
          const osc = ctx.createOscillator();
          const gain = ctx.createGain();
          osc.type = "sine";
          osc.frequency.value = freq;
          gain.gain.setValueAtTime(0.001, now + i * 0.15);
          gain.gain.exponentialRampToValueAtTime(0.22, now + i * 0.15 + 0.03);
          gain.gain.exponentialRampToValueAtTime(0.001, now + i * 0.15 + 0.42);
          osc.connect(gain).connect(ctx.destination);
          osc.start(now + i * 0.15);
          osc.stop(now + i * 0.15 + 0.45);
        });
      }

      function fmtClock(sec) {
        const s = Math.max(0, Math.round(sec));
        return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
      }

      function renderTimers() {
        timersEl.innerHTML = "";
        for (const t of v.timers) {
          const chip = document.createElement("div");
          chip.className = t.ringing ? "vd-timer-chip ringing" : "vd-timer-chip";
          const span = document.createElement("span");
          span.textContent = t.ringing ? `00:00 · ${t.label} (prêt !)` : `${fmtClock(t.remainingSec)} · ${t.label}`;
          const btn = document.createElement("button");
          btn.type = "button";
          btn.textContent = t.ringing ? "OK" : "×";
          btn.onclick = () => {
            v.timers = v.timers.filter(x => x.id !== t.id);
            renderTimers();
          };
          chip.append(span, btn);
          timersEl.appendChild(chip);
        }
      }

      async function acquireWake() {
        if (!("wakeLock" in navigator) || v.wakeLock) return;
        try {
          const w = await navigator.wakeLock.request("screen");
          if (v.mode === "stopped") { w.release().catch(() => {}); return; }
          v.wakeLock = w;
          w.addEventListener("release", () => { if (v.wakeLock === w) v.wakeLock = null; });
        } catch {}
      }

      function releaseWake() {
        if (v.wakeLock) { v.wakeLock.release().catch(() => {}); v.wakeLock = null; }
      }

      function sendEvent(payload) {
        if (v.transport === "ws") {
          if (!v.ws || v.ws.readyState !== WebSocket.OPEN) return false;
          v.ws.send(JSON.stringify(payload));
          return true;
        }
        if (!v.dc || v.dc.readyState !== "open") return false;
        v.dc.send(JSON.stringify(payload));
        return true;
      }

      function bytesToB64(bytes) {
        let bin = "";
        for (let i = 0; i < bytes.length; i += 0x8000) {
          bin += String.fromCharCode.apply(null, bytes.subarray(i, i + 0x8000));
        }
        return btoa(bin);
      }

      function b64ToBytes(b64) {
        const bin = atob(b64);
        const out = new Uint8Array(bin.length);
        for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
        return out;
      }

      function downsample16k(float32, rate) {
        if (rate <= 16000) {
          const out = new Int16Array(float32.length);
          for (let i = 0; i < float32.length; i++) {
            const s = Math.max(-1, Math.min(1, float32[i]));
            out[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
          }
          return out;
        }
        const ratio = rate / 16000;
        const len = Math.floor(float32.length / ratio);
        const out = new Int16Array(len);
        for (let i = 0; i < len; i++) {
          const a = Math.floor(i * ratio);
          const b = Math.min(float32.length, Math.floor((i + 1) * ratio));
          let sum = 0, n = 0;
          for (let j = a; j < b; j++) { sum += float32[j]; n++; }
          const s = Math.max(-1, Math.min(1, n ? sum / n : 0));
          out[i] = s < 0 ? s * 0x8000 : s * 0x7fff;
        }
        return out;
      }

      function stopWsAudio() {
        for (const s of v.wsSources) { try { s.stop(); } catch {} }
        v.wsSources = [];
        v.wsNextPlay = 0;
      }

      function playWsPcm(b64) {
        const ctx = ensureAudioCtx();
        if (!ctx || !b64) return;
        const bytes = b64ToBytes(b64);
        const samples = Math.floor(bytes.byteLength / 2);
        if (samples <= 0) return;
        const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
        const f32 = new Float32Array(samples);
        for (let i = 0; i < samples; i++) f32[i] = view.getInt16(i * 2, true) / 32768;
        const buf = ctx.createBuffer(1, samples, 24000);
        buf.copyToChannel(f32, 0);
        const src = ctx.createBufferSource();
        src.buffer = buf;
        src.connect(ctx.destination);
        const now = ctx.currentTime;
        const t0 = Math.max(now + 0.02, v.wsNextPlay || now + 0.02);
        v.wsNextPlay = t0 + buf.duration;
        v.wsSources.push(src);
        src.onended = () => { v.wsSources = v.wsSources.filter(x => x !== src); };
        src.start(t0);
      }

      function closeTransportOnly() {
        v.intentionalClose = true;
        if (v.wsMicProc) { try { v.wsMicProc.disconnect(); } catch {} v.wsMicProc.onaudioprocess = null; v.wsMicProc = null; }
        if (v.wsMicSource) { try { v.wsMicSource.disconnect(); } catch {} v.wsMicSource = null; }
        if (v.wsMicZero) { try { v.wsMicZero.disconnect(); } catch {} v.wsMicZero = null; }
        stopWsAudio();
        if (v.ws) { try { v.ws.close(); } catch {} v.ws = null; }
        if (v.dc) { try { v.dc.close(); } catch {} v.dc = null; }
        if (v.pc) { try { v.pc.close(); } catch {} v.pc = null; }
        if (remoteAudio.srcObject) remoteAudio.srcObject = null;
      }

      function decodeEvents(raw) {
        const txt = raw instanceof ArrayBuffer ? new TextDecoder().decode(raw) : raw;
        if (typeof txt !== "string") return [];
        const obj = JSON.parse(txt);
        return obj && Array.isArray(obj.events) ? obj.events : obj ? [obj] : [];
      }

      function findRecipeMatches({ query = "", category = "", appliance = "" }) {
        const q = norm(query);
        const words = q.split(/\s+/).filter(w => w.length > 1);
        const catNorm = category && norm(category) !== "all" ? norm(category) : "";
        const appNorm = appliance && norm(appliance) !== "all" ? norm(appliance) : "";

        return RECIPES.map(r => {
          if (catNorm && !norm(r.category || "").includes(catNorm)) return { r, score: 0 };
          if (appNorm && !norm(r.appliance || "").includes(appNorm)) return { r, score: 0 };
          if (!q) return { r, score: 1 };
          const t = norm(r.title);
          let score = 0;
          if (t === q) score += 25;
          else if (t.includes(q)) score += 12;
          for (const w of words) {
            if (t.includes(w)) score += 5;
            else if (r._search.includes(w)) score += 2;
          }
          return { r, score };
        }).filter(x => x.score > 0).sort((a, b) => b.score - a.score);
      }

      function serializeRecipeForVoice(r) {
        const ings = (r.ingredients || []).filter(i => !i.startsWith("## "));
        return {
          slug: r.slug,
          title: r.title,
          category: r.category,
          status: r.status,
          appliance: r.appliance,
          servings: r.servings,
          prep_time: r.prep_time,
          cook_time: r.cook_time,
          rest_time: r.rest_time,
          temperature: r.temperature,
          ingredients: ings,
          steps: r.steps || [],
          notes: r.notes || [],
          issues: r.issues || [],
        };
      }

      function executeTool(name, args = {}) {
        if (name === "search_and_filter_carnet") {
          const query = String(args.query || "").trim();
          const category = String(args.category || "").trim();
          const appliance = String(args.appliance || "").trim();
          const scored = findRecipeMatches({ query, category, appliance });

          // Reflect filter visibly on the carnet screen
          state.query = query;
          const searchEl = document.getElementById("searchInput");
          if (searchEl) searchEl.value = query;
          const clearBtn = document.getElementById("clearSearch");
          if (clearBtn) clearBtn.style.display = query ? "block" : "none";

          if (category) {
            const matchedCat = norm(category) === "all"
              ? "all"
              : ([...new Set(RECIPES.map(r => r.category))].find(c => norm(c).includes(norm(category))) || "all");
            state.category = matchedCat;
            initFilters();
          }
          if (appliance) {
            const appEl = document.getElementById("applianceFilter");
            const matchedApp = norm(appliance) === "all"
              ? "all"
              : ([...new Set(RECIPES.map(r => r.appliance).filter(Boolean))].find(a => norm(a).includes(norm(appliance))) || "all");
            state.appliance = matchedApp;
            if (appEl) appEl.value = matchedApp;
          }

          renderGrid();

          if (args.open_first_match && scored.length > 0) {
            openRecipeBySlug(scored[0].r.slug);
          } else if (state.activeRecipe && !args.open_first_match) {
            closeModal();
          }

          if (scored.length === 0) {
            return { found: 0, message: "Aucune recette ne correspond dans le carnet." };
          }
          return {
            found: scored.length,
            opened_first: Boolean(args.open_first_match),
            top_matches: scored.slice(0, 5).map(({ r }, idx) =>
              idx < 2
                ? serializeRecipeForVoice(r)
                : { slug: r.slug, title: r.title, category: r.category, appliance: r.appliance, cook_time: r.cook_time }
            ),
          };
        }

        if (name === "open_recipe") {
          const target = String(args.slug_or_title || "").trim();
          let match = RECIPES.find(r => r.slug === target || norm(r.title) === norm(target));
          if (!match) {
            const scored = findRecipeMatches({ query: target });
            if (scored.length) match = scored[0].r;
          }
          if (!match) {
            return { ok: false, error: `Recette « ${target} » introuvable dans le carnet.` };
          }
          openRecipeBySlug(match.slug);
          return { ok: true, recipe: serializeRecipeForVoice(match) };
        }

        if (name === "go_to_step") {
          const r = state.activeRecipe;
          if (!r || !Array.isArray(r.steps) || !r.steps.length) {
            return { ok: false, error: "Aucune fiche recette avec étapes n'est ouverte à l'écran." };
          }
          const num = Math.min(Math.max(1, Number(args.step_number) || 1), r.steps.length);
          const idx = num - 1;
          const entry = cooking.get(r.slug) || cooking.touch(r).entry;
          if (args.mark_previous_done && idx > 0) {
            for (let k = 0; k < idx; k++) {
              if (!entry.steps.includes(k)) entry.steps.push(k);
            }
          }
          // Ensure target step is unchecked so it highlights cleanly as current
          entry.steps = entry.steps.filter(s => s < idx);
          cooking.save();
          renderModal();
          renderCookingBar();
          const li = document.querySelector(`.steps-list li[data-sidx="${idx}"]`);
          if (li) {
            li.classList.add("current");
            li.scrollIntoView({ behavior: "smooth", block: "center" });
          }
          return {
            ok: true,
            step_number: num,
            total_steps: r.steps.length,
            step_text: r.steps[idx],
            is_last_step: num === r.steps.length,
          };
        }

        if (name === "toggle_ingredient") {
          const r = state.activeRecipe;
          if (!r || !Array.isArray(r.ingredients)) {
            return { ok: false, error: "Aucune recette ouverte à l'écran." };
          }
          const realIndices = r.ingredients
            .map((txt, origIdx) => ({ txt, origIdx }))
            .filter(x => !x.txt.startsWith("## "));
          const pick = realIndices[(Number(args.ingredient_number) || 1) - 1];
          if (!pick) return { ok: false, error: "Numéro d'ingrédient hors liste." };
          const checked = args.checked !== false;
          const entry = cooking.get(r.slug) || cooking.touch(r).entry;
          entry.ing = checked
            ? [...new Set([...entry.ing, pick.origIdx])]
            : entry.ing.filter(x => x !== pick.origIdx);
          cooking.save();
          renderModal();
          renderCookingBar();
          return { ok: true, ingredient: pick.txt, checked };
        }

        if (name === "manage_timer") {
          const action = String(args.action || "start");
          const label = String(args.label || "Minuteur").trim();
          if (action === "start") {
            const sec = Math.max(1, Math.round(Number(args.duration_seconds) || 60));
            v.timers.push({ id: v.nextTimerId++, label, remainingSec: sec, paused: false, ringing: false });
            renderTimers();
            return { ok: true, status: "started", label, duration_seconds: sec };
          }
          const target = v.timers[v.timers.length - 1];
          if (!target) return { ok: false, error: "Aucun minuteur actif." };
          if (action === "pause") target.paused = true;
          else if (action === "resume") target.paused = false;
          else if (action === "cancel") v.timers = v.timers.filter(t => t.id !== target.id);
          renderTimers();
          return { ok: true, status: action, label: target.label };
        }

        if (name === "add_recipe_to_shopping_list") {
          const target = String(args.slug_or_title || "").trim();
          const r = RECIPES.find(x => x.slug === target || norm(x.title) === norm(target))
            || (target ? findRecipeMatches({ query: target })[0]?.r : state.activeRecipe);
          if (!r) return { ok: false, error: "Recette introuvable dans le carnet." };
          return courses.addRecipe(r, args.add_again === true).then(out => {
            if (out.ok && !out.already_added) courses.showAdded(r, out);
            return { ...out, recipe: r.title };
          });
        }

        if (name === "add_shopping_items") {
          return courses.addItems((Array.isArray(args.items) ? args.items : []).map(String));
        }

        if (name === "get_shopping_list") {
          if (!courses.token) return courses.notLinked;
          return courses.call("list").then(out => !out.ok ? out : {
            ok: true,
            a_acheter: out.items.filter(i => !i.checked).map(i => i.label),
            dans_le_chariot: out.items.filter(i => i.checked).map(i => i.label)
          });
        }

        if (name === "pause_voice_session") {
          setTimeout(() => { if (v.mode === "active") pause(); }, 1300);
          return { ok: true, status: "pausing" };
        }

        return { ok: false, error: `Outil inconnu : ${name}` };
      }

      function handleServerEvent(ev) {
        if (!ev || typeof ev.event_type !== "string") return;
        const t = ev.event_type;
        if (t === "interaction.connected") {
          setDockState("J'écoute", "listen");
        } else if (t === "interaction.status_update") {
          if (ev.status === "in_progress") setDockState("L'assistant répond…", "speak");
          else if (ev.status === "idle" && v.mode === "active") setDockState("J'écoute", "listen");
        } else if (t === "output.audio.start") {
          touch();
          setDockState("L'assistant parle…", "speak");
        } else if (t === "output.audio.append" && ev.data) {
          touch();
          if (v.transport === "ws") {
            setDockState("L'assistant parle…", "speak");
            playWsPcm(ev.data);
          }
        } else if (t === "output.audio.stop") {
          touch();
          if (v.mode === "active") setDockState("J'écoute", "listen");
        } else if (t === "output.interrupted") {
          touch();
          stopWsAudio();
          setDockState("Je t'écoute", "listen");
        } else if (t === "output.transcript.start") {
          touch();
          v.transcripts.set(ev.transcript_id, { src: ev.source || "model", fin: [], tmp: "" });
        } else if (t === "output.transcript.delta") {
          touch();
          const e = v.transcripts.get(ev.transcript_id) || { src: ev.source || "model", fin: [], tmp: "" };
          v.transcripts.set(ev.transcript_id, e);
          if (ev.transcription_type === "interim") e.tmp = ev.text || "";
          else if (ev.text) { e.fin.push(ev.text); e.tmp = ""; }
          const txt = (e.fin.join("") + e.tmp).trim();
          if (txt) transcriptEl.textContent = `${e.src === "user" ? "Toi : " : ""}${txt}`;
        } else if (t === "output.transcript.stop") {
          touch();
          const e = v.transcripts.get(ev.transcript_id);
          if (e) {
            const txt = (e.fin.join("") + e.tmp).trim();
            v.transcripts.delete(ev.transcript_id);
            if (txt) transcriptEl.textContent = `${e.src === "user" ? "Toi : " : ""}${txt}`;
          }
        } else if (t === "function_call") {
          touch();
          const reply = (result, isErr) =>
            sendEvent({ event_type: "function_result", call_id: ev.call_id, name: ev.name, is_error: isErr, result });
          // Les outils du carnet répondent tout de suite, ceux des courses passent par le réseau.
          try {
            const out = executeTool(ev.name, ev.arguments || {});
            if (out instanceof Promise) out.then(r => reply(r, false), err => reply({ error: err.message }, true));
            else reply(out, false);
          } catch (err) {
            reply({ error: err.message }, true);
          }
        } else if (t === "interaction.requires_reconnection") {
          reconnect();
        } else if (t === "error") {
          setDockState(ev.error?.message || "Erreur vocale", "error");
        }
      }

      function waitIce(pc, ms = 2500) {
        if (pc.iceGatheringState === "complete") return Promise.resolve();
        return new Promise(resolve => {
          const timer = setTimeout(() => { pc.removeEventListener("icegatheringstatechange", fn); resolve(); }, ms);
          const fn = () => {
            if (pc.iceGatheringState === "complete") {
              clearTimeout(timer);
              pc.removeEventListener("icegatheringstatechange", fn);
              resolve();
            }
          };
          pc.addEventListener("icegatheringstatechange", fn);
        });
      }

      async function exchangeSdp(offerSdp) {
        try {
          const r = await fetch(`${API_BASE}/interactions/${encodeURIComponent(v.interactionId)}:webrtc`, {
            method: "POST",
            headers: { "Content-Type": "application/json", "x-goog-api-key": v.authToken },
            body: JSON.stringify({ offer_sdp: offerSdp }),
          });
          if (r.ok) {
            const d = await r.json();
            if (d?.answer_sdp) return d.answer_sdp;
          }
        } catch {}
        const fb = await fetch("/api/live-token", {
          method: "POST",
          headers: { "Content-Type": "application/json", "x-edit-pin": state.pin },
          body: JSON.stringify({ action: "webrtc_sdp", interactionId: v.interactionId, authToken: v.authToken, offerSdp }),
        });
        const j = await fb.json();
        if (!fb.ok || !j?.answerSdp) throw new Error(j?.error || "Échec WebRTC");
        return j.answerSdp;
      }

      async function ensureMic() {
        if (!v.localStream || v.localStream.getAudioTracks().every(t => t.readyState === "ended")) {
          v.localStream = await navigator.mediaDevices.getUserMedia({
            audio: { echoCancellation: true, noiseSuppression: true, autoGainControl: true },
          });
        } else {
          v.localStream.getAudioTracks().forEach(t => { t.enabled = true; });
        }
      }

      async function connectWebRtc() {
        closeTransportOnly();
        v.intentionalClose = false;
        v.transport = "webrtc";
        await ensureMic();

        const pc = new RTCPeerConnection({ iceServers: [{ urls: "stun:stun.l.google.com:19302" }] });
        v.pc = pc;

        const tracks = [];
        pc.addEventListener("track", ev => {
          if (v.pc !== pc) return;
          if (ev.track?.kind === "audio" && !tracks.includes(ev.track)) tracks.push(ev.track);
          const stream = tracks.length ? new MediaStream(tracks) : ev.streams?.[0];
          if (stream) {
            remoteAudio.srcObject = stream;
            remoteAudio.play().catch(() => {});
          }
        });

        let settled = false, resOpen, rejOpen;
        const dcReady = new Promise((res, rej) => { resOpen = res; rejOpen = rej; });
        const bindDc = ch => {
          v.dc = ch;
          ch.binaryType = "arraybuffer";
          ch.onopen = () => { if (v.pc === pc && !settled) { settled = true; resOpen(); } };
          ch.onmessage = e => {
            if (v.pc !== pc) return;
            try { for (const ev of decodeEvents(e.data)) handleServerEvent(ev); } catch {}
          };
          ch.onclose = () => {
            if (v.pc === pc && !v.intentionalClose && !v.reconnecting && v.mode === "active") reconnect();
          };
          ch.onerror = () => { if (!settled) { settled = true; rejOpen(new Error("Canal WebRTC fermé")); } };
        };
        pc.addEventListener("datachannel", ev => {
          if (ev.channel && (!ev.channel.label || ev.channel.label === "events")) bindDc(ev.channel);
        });

        v.localStream.getAudioTracks().forEach(t => pc.addTrack(t, v.localStream));
        if (typeof pc.addTransceiver === "function") pc.addTransceiver("video", { direction: "recvonly" });
        bindDc(pc.createDataChannel("events"));

        const offer = await pc.createOffer();
        await pc.setLocalDescription(offer);
        await waitIce(pc, 2500);
        const ans = await exchangeSdp(pc.localDescription?.sdp || offer.sdp);
        await pc.setRemoteDescription({ type: "answer", sdp: ans });

        await Promise.race([
          dcReady,
          new Promise((_, rej) => setTimeout(() => rej(new Error("Délai WebRTC dépassé")), 7500)),
        ]);
      }

      async function connectWebSocket() {
        closeTransportOnly();
        v.intentionalClose = false;
        v.transport = "ws";
        await ensureMic();

        const ws = new WebSocket(`${WS_URL}?auth_token=${encodeURIComponent(v.authToken)}`);
        ws.binaryType = "arraybuffer";
        v.ws = ws;

        await new Promise((resolve, reject) => {
          const timer = setTimeout(() => reject(new Error("Délai WebSocket dépassé")), 10000);
          let ok = false;
          ws.onopen = () => ws.send(JSON.stringify({ event_type: "interaction.connect", id: v.interactionId }));
          ws.onmessage = e => {
            if (v.ws !== ws) return;
            try {
              for (const ev of decodeEvents(e.data)) {
                if (!ok && ev.event_type === "interaction.connected") { ok = true; clearTimeout(timer); resolve(); }
                if (!ok && ev.event_type === "error") { clearTimeout(timer); reject(new Error(ev.error?.message || "Erreur WebSocket")); }
                handleServerEvent(ev);
              }
            } catch {}
          };
          ws.onerror = () => { if (!ok) { clearTimeout(timer); reject(new Error("Connexion WebSocket refusée")); } };
          ws.onclose = ev => {
            if (!ok) { clearTimeout(timer); reject(new Error(`WebSocket fermé (${ev.code})`)); return; }
            if (v.ws === ws && !v.intentionalClose && !v.reconnecting && v.mode === "active") reconnect();
          };
        });

        const ctx = ensureAudioCtx();
        const src = ctx.createMediaStreamSource(v.localStream);
        const proc = ctx.createScriptProcessor(4096, 1, 1);
        const zero = ctx.createGain();
        zero.gain.value = 0;
        let q = [], qLen = 0;
        proc.onaudioprocess = ev => {
          if (v.ws !== ws || ws.readyState !== WebSocket.OPEN || v.mode !== "active") return;
          const down = downsample16k(ev.inputBuffer.getChannelData(0), ctx.sampleRate);
          q.push(down); qLen += down.length;
          if (qLen >= 1600) {
            const merged = new Int16Array(qLen);
            let off = 0;
            for (const p of q) { merged.set(p, off); off += p.length; }
            q = []; qLen = 0;
            ws.send(JSON.stringify({ event_type: "input.audio.append", data: bytesToB64(new Uint8Array(merged.buffer)) }));
          }
        };
        src.connect(proc);
        proc.connect(zero);
        zero.connect(ctx.destination);
        v.wsMicSource = src; v.wsMicProc = proc; v.wsMicZero = zero;
      }

      async function connectBest() {
        try { await connectWebRtc(); }
        catch {
          setDockState("Connexion WebSocket…", "");
          await connectWebSocket();
        }
      }

      function currentStepNumFor(r) {
        if (!r || !Array.isArray(r.steps) || !r.steps.length) return 1;
        const e = cooking.get(r.slug);
        if (!e || !e.steps.length) return 1;
        const done = new Set(e.steps);
        const firstUndone = r.steps.findIndex((_, i) => !done.has(i));
        return firstUndone >= 0 ? firstUndone + 1 : r.steps.length;
      }

      async function start(recipe = null) {
        v.pendingRecipe = recipe;
        if (!state.pin) {
          v.mode = "pin";
          setDockState("Code du carnet requis", "paused");
          transcriptEl.textContent = "Entre le code secret du carnet une seule fois pour activer l'assistant vocal.";
          updateButtons();
          pinInput.focus();
          return;
        }

        ensureAudioCtx();
        v.mode = "connecting";
        v.voice = voiceSel ? voiceSel.value : v.voice;
        localStorage.setItem(VOICE_KEY, v.voice);
        setDockState("Connexion vocale…", "");
        transcriptEl.textContent = "Ouverture du micro (sans bip)…";
        updateButtons();

        try {
          await ensureMic();
          await acquireWake();
          const stepNum = currentStepNumFor(recipe);
          const res = await fetch("/api/live-token", {
            method: "POST",
            headers: { "Content-Type": "application/json", "x-edit-pin": state.pin },
            body: JSON.stringify({
              recipeSlug: recipe ? recipe.slug : null,
              recipe: recipe || null,
              currentStepNumber: stepNum,
              cookingSlugs: cooking.list.map(e => e.slug),
              voice: v.voice,
            }),
          });
          const data = await res.json();
          if (res.status === 401 || data?.authError) {
            state.pin = "";
            localStorage.removeItem(PIN_STORAGE_KEY);
            v.mode = "pin";
            setDockState("Code incorrect", "error");
            transcriptEl.textContent = data?.error || "Code incorrect.";
            updateButtons();
            return;
          }
          if (!res.ok || !data?.ok) throw new Error(data?.detail || data?.error || "Erreur serveur");

          v.interactionId = data.interactionId;
          v.authToken = data.authToken;
          await connectBest();

          v.mode = "active";
          touch();
          setDockState("J'écoute", "listen");
          updateButtons();

          const kick = recipe
            ? `On cuisine « ${recipe.title} » ! Salue brièvement en une phrase et lis l'étape ${stepNum}.`
            : "Je suis sur l'accueil du carnet. Dis brièvement en une courte phrase que tu m'écoutes pour chercher ou ouvrir une recette.";
          sendEvent({ event_type: "input", content: [{ type: "text", text: kick }] });
        } catch (err) {
          stop();
          showToast(`Voix indisponible : ${err.message}`);
        }
      }

      async function startForRecipe(r) {
        if (v.mode === "active") {
          const stepNum = currentStepNumFor(r);
          sendEvent({
            event_type: "input",
            content: [{
              type: "text",
              text: `Je viens d'ouvrir la fiche « ${r.title} » (${JSON.stringify(serializeRecipeForVoice(r))}). Passe sur cette recette et lis l'étape ${stepNum}.`,
            }],
          });
          return;
        }
        await start(r);
      }

      function pause() {
        if (v.mode !== "active") return;
        sendEvent({ event_type: "interaction.disconnect" });
        closeTransportOnly();
        if (v.localStream) v.localStream.getAudioTracks().forEach(t => { t.enabled = false; });
        v.mode = "paused";
        setDockState("En veille (0 crédit)", "paused");
        updateButtons();
      }

      async function resume() {
        if (v.mode !== "paused") return;
        if (!v.interactionId || !v.authToken) return start(state.activeRecipe);
        ensureAudioCtx();
        v.mode = "connecting";
        setDockState("Reprise de l'écoute…", "");
        updateButtons();
        try {
          await connectBest();
          v.mode = "active";
          touch();
          setDockState("J'écoute", "listen");
          updateButtons();
          sendEvent({ event_type: "input", content: [{ type: "text", text: "Je reprends l'écoute. Dis en 3 mots que tu es là." }] });
        } catch {
          await start(state.activeRecipe);
        }
      }

      async function reconnect() {
        if (v.reconnecting || v.mode !== "active") return;
        v.reconnecting = true;
        try { await connectBest(); }
        catch { pause(); }
        finally { v.reconnecting = false; }
      }

      function stop() {
        sendEvent({ event_type: "interaction.complete" });
        closeTransportOnly();
        if (v.localStream) {
          v.localStream.getTracks().forEach(t => t.stop());
          v.localStream = null;
        }
        releaseWake();
        v.mode = "stopped";
        v.interactionId = null;
        v.authToken = null;
        dock.className = "voice-dock";
        document.body.classList.remove("has-voice-dock");
        if (searchVoiceBtn) searchVoiceBtn.classList.remove("active");
      }

      if (headerVoiceBtn) headerVoiceBtn.addEventListener("click", () => {
        if (v.mode === "stopped") start(state.activeRecipe);
        else if (v.mode === "paused") resume();
        else pause();
      });

      if (searchVoiceBtn) searchVoiceBtn.addEventListener("click", () => {
        if (v.mode === "stopped") start(null);
        else if (v.mode === "paused") resume();
        else pause();
      });

      pauseBtn.addEventListener("click", () => (v.mode === "paused" ? resume() : pause()));
      resumeBtn.addEventListener("click", () => resume());
      stopBtn.addEventListener("click", () => stop());

      voiceSel.addEventListener("change", () => {
        v.voice = voiceSel.value;
        localStorage.setItem(VOICE_KEY, v.voice);
        if (v.mode === "active" || v.mode === "paused") {
          const r = state.activeRecipe;
          stop();
          start(r);
        }
      });

      pinForm.addEventListener("submit", async e => {
        e.preventDefault();
        const cand = pinInput.value.trim();
        if (!cand) return;
        pinSubmit.disabled = true;
        try {
          const r = await fetch("/api/live-token", {
            method: "POST",
            headers: { "Content-Type": "application/json", "x-edit-pin": cand },
            body: JSON.stringify({ action: "verify_pin" }),
          });
          const d = await r.json();
          if (!r.ok || !d.ok) {
            transcriptEl.textContent = d.error || "Code incorrect.";
            return;
          }
          state.pin = cand;
          localStorage.setItem(PIN_STORAGE_KEY, cand);
          pinInput.value = "";
          refreshAuthGateUI();
          await start(v.pendingRecipe);
        } catch (err) {
          transcriptEl.textContent = `Erreur réseau : ${err.message}`;
        } finally {
          pinSubmit.disabled = false;
        }
      });

      setInterval(() => {
        if (v.mode === "active" && v.lastActivityAt > 0 && Date.now() - v.lastActivityAt >= IDLE_MS) {
          pause();
          showToast("Micro mis en veille après 3 min de silence (0 crédit).");
        }
        if (v.timers.length) {
          let changed = false;
          for (const t of v.timers) {
            if (!t.paused && !t.ringing && t.remainingSec > 0) {
              t.remainingSec--;
              changed = true;
              if (t.remainingSec === 0) { t.ringing = true; playChime(); }
            } else if (t.ringing) {
              playChime();
            }
          }
          if (changed) renderTimers();
        }
      }, 1000);

      document.addEventListener("visibilitychange", () => {
        if (v.mode !== "stopped" && !v.wakeLock && document.visibilityState === "visible") acquireWake();
      });

      return { start, startForRecipe, pause, resume, stop };
    })();

    syncLiveState();

    if ("serviceWorker" in navigator && location.protocol.startsWith("http")) {
      window.addEventListener("load", () => {
        navigator.serviceWorker.register("sw.js").catch(() => {});
      });
    }
  </script>
</body>
</html>
"""


def load_site_config() -> dict:
    cfg = dict(DEFAULT_SITE_CONFIG)
    cfg["colors"] = dict(DEFAULT_SITE_CONFIG["colors"])
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, encoding="utf-8") as f:
            loaded = json.load(f)
        loaded_colors = loaded.get("colors") or {}
        cfg.update(loaded)
        cfg["colors"] = {**DEFAULT_SITE_CONFIG["colors"], **loaded_colors}
    return cfg


def build_manifest(site_config: dict) -> dict:
    colors = site_config.get("colors") or {}
    return {
        "name": site_config.get("title") or DEFAULT_SITE_CONFIG["title"],
        "short_name": site_config.get("short_title") or DEFAULT_SITE_CONFIG["short_title"],
        "description": "Carnet de recettes familial consultable et modifiable en discutant.",
        "lang": "fr",
        "start_url": "./",
        "scope": "./",
        "display": "standalone",
        "orientation": "any",
        "background_color": colors.get("bg", "#FAF6F0"),
        "theme_color": colors.get("accent", "#B8533A"),
        "share_target": {
            "action": "./share-target",
            "method": "POST",
            "enctype": "multipart/form-data",
            "params": {
                "title": "share_title",
                "text": "share_text",
                "url": "share_url",
                "files": [
                    {
                        "name": "share_files",
                        "accept": [
                            "image/jpeg",
                            "image/png",
                            "image/webp",
                            "image/gif",
                            ".jpg",
                            ".jpeg",
                            ".png",
                            ".webp",
                            ".gif",
                        ],
                    }
                ],
            },
        },
        "icons": [
            {
                "src": "icons/icon-192.png",
                "sizes": "192x192",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": "icons/icon-512.png",
                "sizes": "512x512",
                "type": "image/png",
                "purpose": "any maskable",
            },
            {
                "src": "icons/icon.svg",
                "sizes": "any",
                "type": "image/svg+xml",
            },
        ],
    }


def build_csp(html, site_config):
    """N'autorise que le script de cette page, par son empreinte : du code injecté ne s'exécute pas."""
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    if len(scripts) != 1:
        raise ValueError(f"Un seul script attendu dans la page, {len(scripts)} trouvé(s).")
    digest = base64.b64encode(hashlib.sha256(scripts[0].encode("utf-8")).digest()).decode()
    connect = ["'self'", "https://generativelanguage.googleapis.com", "wss://generativelanguage.googleapis.com"]
    courses = str(site_config.get("courses_url") or "").strip().rstrip("/")
    if re.fullmatch(r"https://[A-Za-z0-9.-]+|http://(127\.0\.0\.1|localhost):\d+", courses):
        connect.append(courses)
    return "; ".join([
        "default-src 'self'",
        f"script-src 'sha256-{digest}'",
        "style-src 'unsafe-inline'",
        "img-src 'self' data:",
        f"connect-src {' '.join(connect)}",
        "worker-src 'self'",
        "object-src 'none'",
        "base-uri 'none'",
        "form-action 'self'",
    ])


def main():
    with open(DATA_PATH, encoding="utf-8") as f:
        recipes = json.load(f)

    site_config = load_site_config()

    # Aucun « < » dans les données : ni </script> ni <!-- ne peuvent perturber la page.
    recipes_json = json.dumps(recipes, ensure_ascii=False).replace("<", "\\u003c")
    config_json = json.dumps(site_config, ensure_ascii=False).replace("<", "\\u003c")

    title_esc = (
        str(site_config.get("title") or DEFAULT_SITE_CONFIG["title"])
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )
    short_esc = (
        str(site_config.get("short_title") or DEFAULT_SITE_CONFIG["short_title"])
        .replace("&", "&amp;")
        .replace('"', "&quot;")
    )
    accent = (site_config.get("colors") or {}).get("accent", "#B8533A")
    # « <\/ » reste du CSS valide mais ne peut plus fermer la balise <style>, quelle que soit la casse.
    custom_css = str(site_config.get("custom_css") or "").replace("</", "<\\/")

    values = {
        "__RECIPES_JSON__": recipes_json,
        "__SITE_CONFIG_JSON__": config_json,
        "__PAGE_TITLE__": title_esc,
        "__SHORT_TITLE__": short_esc,
        "__THEME_ACCENT__": accent,
        "__CUSTOM_CSS__": custom_css,
    }
    # En une seule passe : un texte de recette contenant l'un de ces repères n'est pas remplacé à son tour.
    html = re.sub("|".join(values), lambda m: values[m[0]], HTML_TEMPLATE)
    html = html.replace("__CSP__", build_csp(html, site_config), 1)

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        f.write(html)

    manifest = build_manifest(site_config)
    with open(MANIFEST_PATH, "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    print(
        f"Generated {OUT_PATH} ({len(html):,} bytes, {len(recipes)} recipes) and {MANIFEST_PATH}"
    )


if __name__ == "__main__":
    main()
