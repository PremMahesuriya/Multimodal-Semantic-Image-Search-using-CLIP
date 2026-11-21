import os
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image, ImageDraw, ImageFont
import numpy as np

OUTPUT_DIR = Path("docs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------------------------------------
# 0. PDEU Grayscale Logo for Title Page
# -------------------------------------------------------------
def make_bw_logo():
    src = OUTPUT_DIR / "pdeu_logo.png"
    dst = OUTPUT_DIR / "pdeu_logo_bw.png"
    if src.exists():
        im = Image.open(src).convert("L")
        im.save(dst)
        print("Generated pdeu_logo_bw.png")

# -------------------------------------------------------------
# 1. Figure 1.1: Semantic Gap
# -------------------------------------------------------------
def gen_fig1_1():
    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis('off')

    # Left Box: Low-Level Pixels
    box_left = patches.FancyBboxPatch((0.5, 1.2), 2.8, 2.8, boxstyle="round,pad=0.2",
                                      facecolor="#F1F5F9", edgecolor="#64748B", linewidth=1.5)
    ax.add_patch(box_left)
    ax.text(1.9, 3.4, "Low-Level Pixel Space", fontsize=11, fontweight='bold', ha='center', va='center', color="#0F172A")
    ax.text(1.9, 2.7, "Raw Pixel Array [224x224x3]\nColor Intensities (RGB)\nTexture Descriptors (SIFT)\nEdges, Gradients, Corners",
            fontsize=8.5, ha='center', va='center', color="#334155", linespacing=1.4)
    ax.text(1.9, 1.7, "[[0.48, 0.45, 0.40],\n [0.47, 0.44, 0.39], ...]",
            fontsize=7.5, fontfamily='monospace', ha='center', va='center', color="#475569")

    # Right Box: Human Mental Concept
    box_right = patches.FancyBboxPatch((6.7, 1.2), 2.8, 2.8, boxstyle="round,pad=0.2",
                                       facecolor="#F1F5F9", edgecolor="#64748B", linewidth=1.5)
    ax.add_patch(box_right)
    ax.text(8.1, 3.4, "High-Level Conceptual Space", fontsize=11, fontweight='bold', ha='center', va='center', color="#0F172A")
    ax.text(8.1, 2.7, "Human Mental Models\nContextual Actions\nAbstract Relationships\nEmotional Mood & Lighting",
            fontsize=8.5, ha='center', va='center', color="#334155", linespacing=1.4)
    ax.text(8.1, 1.7, "“Golden sunset over water”\n“Dog running across lawn”",
            fontsize=8.5, fontstyle='italic', ha='center', va='center', color="#0369A1")

    # Center Chasm: Semantic Gap
    ax.plot([3.4, 6.6], [1.3, 1.3], color="#DC2626", linestyle="--", linewidth=1.5)
    ax.text(5.0, 1.0, "The Traditional Semantic Gap (TBIR / CBIR)", fontsize=9, fontweight='bold', color="#DC2626", ha='center')

    # Bridge: CLIP Joint Latent Space
    bridge = patches.FancyBboxPatch((3.7, 2.0), 2.6, 1.5, boxstyle="round,pad=0.15",
                                    facecolor="#0284C7", edgecolor="#0369A1", linewidth=1.5)
    ax.add_patch(bridge)
    ax.text(5.0, 2.9, "CLIP Foundation Model", fontsize=10, fontweight='bold', color="white", ha='center')
    ax.text(5.0, 2.4, "Shared Latent Metric Space\nL2-Normalized R^512 Vectors\nCosine Similarity S_C(q, v)",
            fontsize=8, color="#F0F9FF", ha='center', linespacing=1.3)

    # Connecting Arrows
    arrow_left = patches.FancyArrowPatch((3.3, 2.7), (3.7, 2.7), arrowstyle='<->', mutation_scale=15, color="#0284C7", linewidth=2)
    arrow_right = patches.FancyArrowPatch((6.3, 2.7), (6.7, 2.7), arrowstyle='<->', mutation_scale=15, color="#0284C7", linewidth=2)
    ax.add_patch(arrow_left)
    ax.add_patch(arrow_right)

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig1_1_semantic_gap.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig1_1_semantic_gap.png")

# -------------------------------------------------------------
# 2. Figure 2.1: Contrastive Learning Objective
# -------------------------------------------------------------
def gen_fig2_1():
    fig, ax = plt.subplots(figsize=(8, 4.2), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis('off')

    # Vision Encoder block
    b_vis = patches.FancyBboxPatch((0.5, 3.8), 2.6, 1.6, boxstyle="round,pad=0.1",
                                   facecolor="#EFF6FF", edgecolor="#3B82F6", linewidth=1.5)
    ax.add_patch(b_vis)
    ax.text(1.8, 4.9, "Vision Transformer", fontsize=10.5, fontweight='bold', ha='center', color="#1E3A8A")
    ax.text(1.8, 4.3, "f_theta(x^I) [ViT-B-16]\nImage Batch: I_1, ..., I_N", fontsize=8.5, ha='center', color="#1E40AF")

    # Text Encoder block
    b_txt = patches.FancyBboxPatch((0.5, 0.8), 2.6, 1.6, boxstyle="round,pad=0.1",
                                   facecolor="#F0FDF4", edgecolor="#22C55E", linewidth=1.5)
    ax.add_patch(b_txt)
    ax.text(1.8, 1.9, "Text Transformer", fontsize=10.5, fontweight='bold', ha='center', color="#14532D")
    ax.text(1.8, 1.3, "g_phi(x^T) [BPE 77 Tokens]\nText Batch: T_1, ..., T_N", fontsize=8.5, ha='center', color="#166534")

    # Contrastive Matrix Grid (Right side)
    matrix_x, matrix_y = 5.2, 1.2
    n_dim = 4
    cell_w, cell_h = 0.9, 0.9
    
    # Headers
    ax.text(matrix_x + 1.8, matrix_y + 4 * cell_h + 0.4, "Text Embeddings (T_1, T_2, ..., T_N)", fontsize=9.5, fontweight='bold', ha='center', color="#14532D")
    ax.text(matrix_x - 0.7, matrix_y + 1.8, "Image\nEmbeddings\n(I_1, ..., I_N)", fontsize=9.5, fontweight='bold', ha='center', va='center', color="#1E3A8A")

    for i in range(n_dim):
        ax.text(matrix_x + i * cell_w + cell_w/2, matrix_y + 4 * cell_h + 0.1, f"T_{i+1}", fontsize=8.5, ha='center', va='bottom')
        ax.text(matrix_x - 0.2, matrix_y + (3 - i) * cell_h + cell_h/2, f"I_{i+1}", fontsize=8.5, ha='right', va='center')
        for j in range(n_dim):
            x = matrix_x + j * cell_w
            y = matrix_y + (3 - i) * cell_h
            if i == j:
                rect = patches.Rectangle((x, y), cell_w, cell_h, facecolor="#86EFAC", edgecolor="#16A34A", linewidth=1.5)
                ax.add_patch(rect)
                ax.text(x + cell_w/2, y + cell_h/2, "+", fontsize=14, fontweight='bold', ha='center', va='center', color="#14532D")
            else:
                rect = patches.Rectangle((x, y), cell_w, cell_h, facecolor="#FEE2E2", edgecolor="#F87171", linewidth=1.0)
                ax.add_patch(rect)
                ax.text(x + cell_w/2, y + cell_h/2, "-", fontsize=14, ha='center', va='center', color="#991B1B")

    # Projection Arrows
    arr1 = patches.FancyArrowPatch((3.1, 4.6), (4.8, 3.8), arrowstyle='->', mutation_scale=15, color="#1D4ED8", linewidth=1.8)
    arr2 = patches.FancyArrowPatch((3.1, 1.6), (4.8, 2.4), arrowstyle='->', mutation_scale=15, color="#15803D", linewidth=1.8)
    ax.add_patch(arr1)
    ax.add_patch(arr2)

    # Explanation callout
    box_exp = patches.FancyBboxPatch((5.0, 0.2), 4.2, 0.75, boxstyle="round,pad=0.1",
                                     facecolor="#F8FAFC", edgecolor="#94A3B8", linewidth=1.0)
    ax.add_patch(box_exp)
    ax.text(7.1, 0.57, "Diagonal (+): Maximize Cosine Similarity (Positive Image-Text Pairs)", fontsize=7.5, color="#166534", ha='center', fontweight='bold')
    ax.text(7.1, 0.35, "Off-Diagonal (-): Minimize Cosine Similarity (Negative Pairings via InfoNCE)", fontsize=7.5, color="#991B1B", ha='center')

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig2_1_contrastive_objective.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig2_1_contrastive_objective.png")

# -------------------------------------------------------------
# 3. Figure 3.1: System Architecture
# -------------------------------------------------------------
def gen_fig3_1():
    fig, ax = plt.subplots(figsize=(8.5, 5.0), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.2)
    ax.axis('off')

    # Layer 1: Frontend (Top)
    b_fe = patches.FancyBboxPatch((0.5, 4.7), 9.0, 1.2, boxstyle="round,pad=0.1",
                                  facecolor="#F8FAFC", edgecolor="#475569", linewidth=1.5)
    ax.add_patch(b_fe)
    ax.text(5.0, 5.5, "PRESENTATION TIER: React 19 + TypeScript + Vite + Tailwind CSS", fontsize=10.5, fontweight='bold', ha='center', color="#0F172A")
    ax.text(2.0, 5.0, "SearchBar Component\n(/, Ctrl+K instant focus)", fontsize=8, ha='center', color="#334155")
    ax.text(4.0, 5.0, "FilterBar Control\n(Collections, Orientations)", fontsize=8, ha='center', color="#334155")
    ax.text(6.0, 5.0, "ResultGrid / Lightbox\n(Multi-density 1/2/3, Quick Look)", fontsize=8, ha='center', color="#334155")
    ax.text(8.0, 5.0, "UploadModal\n(Drag & drop, Folder uploads)", fontsize=8, ha='center', color="#334155")

    # REST API Connection Arrow
    arr_api = patches.FancyArrowPatch((5.0, 4.7), (5.0, 3.8), arrowstyle='<->', mutation_scale=15, color="#0284C7", linewidth=2)
    ax.add_patch(arr_api)
    ax.text(5.2, 4.25, "HTTP REST API (Vite Proxy :5173 -> :8000)", fontsize=8.5, fontweight='bold', color="#0284C7")

    # Layer 2: Backend (Middle)
    b_be = patches.FancyBboxPatch((0.5, 2.2), 9.0, 1.6, boxstyle="round,pad=0.1",
                                  facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.5)
    ax.add_patch(b_be)
    ax.text(5.0, 3.4, "APPLICATION & RETRIEVAL TIER: FastAPI (Asynchronous Python 3.11 Runtime)", fontsize=10.5, fontweight='bold', ha='center', color="#1E3A8A")
    
    # Sub-modules inside backend
    b_mod1 = patches.FancyBboxPatch((0.8, 2.4), 2.5, 0.75, boxstyle="round,pad=0.08", facecolor="white", edgecolor="#93C5FD")
    ax.add_patch(b_mod1)
    ax.text(2.05, 2.77, "Lifespan Singleton Store", fontsize=8.5, fontweight='bold', ha='center', color="#1E40AF")
    
    b_mod2 = patches.FancyBboxPatch((3.7, 2.4), 2.5, 0.75, boxstyle="round,pad=0.08", facecolor="white", edgecolor="#93C5FD")
    ax.add_patch(b_mod2)
    ax.text(4.95, 2.77, "Zero-Trust Path Guard", fontsize=8.5, fontweight='bold', ha='center', color="#1E40AF")

    b_mod3 = patches.FancyBboxPatch((6.6, 2.4), 2.6, 0.75, boxstyle="round,pad=0.08", facecolor="white", edgecolor="#93C5FD")
    ax.add_patch(b_mod3)
    ax.text(7.9, 2.77, "Reciprocal Rank Fusion Engine", fontsize=8.5, fontweight='bold', ha='center', color="#1E40AF")

    # Layer 3: Persistence and AI Engine (Bottom)
    # Bottom Left: AI Engine
    b_ai = patches.FancyBboxPatch((0.5, 0.3), 4.2, 1.5, boxstyle="round,pad=0.1",
                                  facecolor="#FAF5FF", edgecolor="#9333EA", linewidth=1.5)
    ax.add_patch(b_ai)
    ax.text(2.6, 1.45, "INFERENCE ENGINE", fontsize=10, fontweight='bold', ha='center', color="#581C87")
    ax.text(2.6, 1.0, "OpenCLIP ViT-B-16 (openai)\nPyTorch 2.6.0 + CUDA 12.4 (RTX 3050)\nMulti-Crop Spatial Pooling (Panoramas/Screenshots)", fontsize=7.5, ha='center', color="#6B21A8", linespacing=1.3)

    # Bottom Right: Storage
    b_db = patches.FancyBboxPatch((5.3, 0.3), 4.2, 1.5, boxstyle="round,pad=0.1",
                                  facecolor="#F0FDF4", edgecolor="#16A34A", linewidth=1.5)
    ax.add_patch(b_db)
    ax.text(7.4, 1.45, "STORAGE & VECTOR INDEX TIER", fontsize=10, fontweight='bold', ha='center', color="#14532D")
    ax.text(7.4, 1.0, "SQLite Database (WAL Mode, images & embeddings)\nFTS5 Inverted Index (Optical Character Recognition)\nIn-Memory NumPy BLAS Dot-Product Matrix (M @ q)", fontsize=7.5, ha='center', color="#166534", linespacing=1.3)

    # Connecting vertical arrows
    arr_ai = patches.FancyArrowPatch((2.6, 2.2), (2.6, 1.8), arrowstyle='<->', mutation_scale=12, color="#9333EA", linewidth=1.5)
    arr_db = patches.FancyArrowPatch((7.4, 2.2), (7.4, 1.8), arrowstyle='<->', mutation_scale=12, color="#16A34A", linewidth=1.5)
    ax.add_patch(arr_ai)
    ax.add_patch(arr_db)

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig3_1_system_architecture.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig3_1_system_architecture.png")

# -------------------------------------------------------------
# 4. Figure 3.2: Multi-Crop Spatial Pooling
# -------------------------------------------------------------
def gen_fig3_2():
    fig, ax = plt.subplots(figsize=(8.2, 4.0), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis('off')

    # Original Image (High aspect ratio screenshot)
    rect_orig = patches.Rectangle((0.6, 0.8), 1.6, 3.4, facecolor="#F1F5F9", edgecolor="#334155", linewidth=1.5)
    ax.add_patch(rect_orig)
    ax.text(1.4, 4.4, "High Aspect Ratio\nInput Image (H/W >= 1.6)", fontsize=8.5, fontweight='bold', ha='center', color="#0F172A")
    
    # Dotted crop zones on original
    c_top = patches.Rectangle((0.6, 2.8), 1.6, 1.4, facecolor="#BAE6FD", alpha=0.5, edgecolor="#0284C7", linestyle="--", linewidth=1.5)
    c_mid = patches.Rectangle((0.6, 1.8), 1.6, 1.4, facecolor="#BBF7D0", alpha=0.5, edgecolor="#16A34A", linestyle="--", linewidth=1.5)
    c_bot = patches.Rectangle((0.6, 0.8), 1.6, 1.4, facecolor="#FED7AA", alpha=0.5, edgecolor="#EA580C", linestyle="--", linewidth=1.5)
    ax.add_patch(c_top)
    ax.add_patch(c_mid)
    ax.add_patch(c_bot)
    ax.text(1.4, 3.5, "Crop 1 (Top)", fontsize=8, color="#0369A1", ha='center', fontweight='bold')
    ax.text(1.4, 2.5, "Crop 2 (Center)", fontsize=8, color="#15803D", ha='center', fontweight='bold')
    ax.text(1.4, 1.5, "Crop 3 (Bottom)", fontsize=8, color="#C2410C", ha='center', fontweight='bold')

    # Arrow from orig to crops
    ax.annotate("", xy=(3.0, 2.5), xytext=(2.3, 2.5), arrowprops=dict(arrowstyle="->", lw=2, color="#475569"))

    # Three independent crops
    cr1 = patches.Rectangle((3.2, 3.3), 1.1, 1.1, facecolor="#BAE6FD", edgecolor="#0284C7", linewidth=1.5)
    cr2 = patches.Rectangle((3.2, 1.95), 1.1, 1.1, facecolor="#BBF7D0", edgecolor="#16A34A", linewidth=1.5)
    cr3 = patches.Rectangle((3.2, 0.6), 1.1, 1.1, facecolor="#FED7AA", edgecolor="#EA580C", linewidth=1.5)
    ax.add_patch(cr1); ax.add_patch(cr2); ax.add_patch(cr3)
    ax.text(3.75, 3.85, "Crop 1", fontsize=8, ha='center', color="#0369A1", fontweight='bold')
    ax.text(3.75, 2.5, "Crop 2", fontsize=8, ha='center', color="#15803D", fontweight='bold')
    ax.text(3.75, 1.15, "Crop 3", fontsize=8, ha='center', color="#C2410C", fontweight='bold')

    # Arrows to encoders
    ax.annotate("", xy=(5.0, 3.85), xytext=(4.4, 3.85), arrowprops=dict(arrowstyle="->", lw=1.5, color="#0284C7"))
    ax.annotate("", xy=(5.0, 2.5), xytext=(4.4, 2.5), arrowprops=dict(arrowstyle="->", lw=1.5, color="#16A34A"))
    ax.annotate("", xy=(5.0, 1.15), xytext=(4.4, 1.15), arrowprops=dict(arrowstyle="->", lw=1.5, color="#EA580C"))

    # CLIP Encoders
    for y_val, col in [(3.55, "#0284C7"), (2.2, "#16A34A"), (0.85, "#EA580C")]:
        b = patches.FancyBboxPatch((5.0, y_val), 1.6, 0.6, boxstyle="round,pad=0.08", facecolor="#F8FAFC", edgecolor=col, linewidth=1.5)
        ax.add_patch(b)
        ax.text(5.8, y_val + 0.3, "CLIP ViT-B-16", fontsize=7.5, fontweight='bold', ha='center', va='center', color="#1E293B")

    # Pooling node
    ax.annotate("", xy=(7.4, 2.5), xytext=(6.7, 3.85), arrowprops=dict(arrowstyle="->", lw=1.5, color="#64748B"))
    ax.annotate("", xy=(7.4, 2.5), xytext=(6.7, 2.5), arrowprops=dict(arrowstyle="->", lw=1.5, color="#64748B"))
    ax.annotate("", xy=(7.4, 2.5), xytext=(6.7, 1.15), arrowprops=dict(arrowstyle="->", lw=1.5, color="#64748B"))

    b_pool = patches.FancyBboxPatch((7.4, 1.8), 2.2, 1.4, boxstyle="round,pad=0.1",
                                   facecolor="#FEF3C7", edgecolor="#D97706", linewidth=1.5)
    ax.add_patch(b_pool)
    ax.text(8.5, 2.8, "Spatial Mean-Pool", fontsize=9, fontweight='bold', ha='center', color="#92400E")
    ax.text(8.5, 2.4, "v_avg = 1/3 sum(v_c)", fontsize=8, ha='center', fontfamily='monospace', color="#78350F")
    ax.text(8.5, 2.05, "L2-Normalization (||v||_2 = 1)\nOutput Vector in R^512", fontsize=7.5, ha='center', color="#78350F")

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig3_2_multicrop_pooling.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig3_2_multicrop_pooling.png")

# -------------------------------------------------------------
# 5. Figure 4.1: React Component Hierarchy
# -------------------------------------------------------------
def gen_fig4_1():
    fig, ax = plt.subplots(figsize=(8.2, 3.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5)
    ax.axis('off')

    # Root App
    b_app = patches.FancyBboxPatch((4.0, 4.0), 2.0, 0.7, boxstyle="round,pad=0.08", facecolor="#1E293B", edgecolor="#0F172A")
    ax.add_patch(b_app)
    ax.text(5.0, 4.35, "App (Root Container)", fontsize=9, fontweight='bold', ha='center', color="white")

    # SearchPage
    b_sp = patches.FancyBboxPatch((3.7, 2.8), 2.6, 0.7, boxstyle="round,pad=0.08", facecolor="#3B82F6", edgecolor="#1D4ED8")
    ax.add_patch(b_sp)
    ax.text(5.0, 3.15, "SearchPage (State & Routing)", fontsize=9, fontweight='bold', ha='center', color="white")
    ax.annotate("", xy=(5.0, 3.5), xytext=(5.0, 4.0), arrowprops=dict(arrowstyle="->", lw=1.5, color="#475569"))

    # Children of SearchPage
    children = [
        (0.5, 1.2, "SearchBar\n(Focus / & kbd)", "#F1F5F9", "#64748B"),
        (2.4, 1.2, "FilterBar\n(Segmented Pills)", "#F1F5F9", "#64748B"),
        (4.3, 1.2, "UploadModal\n(Folder & Drops)", "#F1F5F9", "#64748B"),
        (6.2, 1.2, "ResultGrid\n(Densities 1, 2, 3)", "#F1F5F9", "#64748B"),
        (8.1, 1.2, "Lightbox\n(macOS Quick Look)", "#F1F5F9", "#64748B"),
    ]

    for x, y, label, bg, border in children:
        b = patches.FancyBboxPatch((x, y), 1.6, 0.85, boxstyle="round,pad=0.08", facecolor=bg, edgecolor=border, linewidth=1.2)
        ax.add_patch(b)
        ax.text(x + 0.8, y + 0.42, label, fontsize=7.5, ha='center', va='center', color="#0F172A", linespacing=1.2)
        ax.annotate("", xy=(x + 0.8, y + 0.85), xytext=(5.0, 2.8), arrowprops=dict(arrowstyle="->", lw=1.2, color="#94A3B8"))

    # Subchild of ResultGrid
    b_card = patches.FancyBboxPatch((6.2, 0.1), 1.6, 0.6, boxstyle="round,pad=0.06", facecolor="#EFF6FF", edgecolor="#3B82F6", linewidth=1.0)
    ax.add_patch(b_card)
    ax.text(7.0, 0.4, "ImageCard Component", fontsize=7.5, fontweight='bold', ha='center', color="#1E40AF")
    ax.annotate("", xy=(7.0, 0.7), xytext=(7.0, 1.2), arrowprops=dict(arrowstyle="->", lw=1.2, color="#3B82F6"))

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig4_1_component_hierarchy.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig4_1_component_hierarchy.png")

# -------------------------------------------------------------
# 6. Figure 4.2: Matte Desktop Workspace Interface
# -------------------------------------------------------------
def gen_fig4_2():
    fig, ax = plt.subplots(figsize=(8.5, 4.6), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6)
    ax.axis('off')

    # Browser Window Chrome
    b_window = patches.FancyBboxPatch((0.5, 0.3), 9.0, 5.4, boxstyle="round,pad=0.1",
                                      facecolor="#F9FAFB", edgecolor="#CBD5E1", linewidth=1.5)
    ax.add_patch(b_window)
    
    # Titlebar
    b_title = patches.Rectangle((0.5, 5.2), 9.0, 0.5, facecolor="#F1F5F9", edgecolor="#CBD5E1", linewidth=1.0)
    ax.add_patch(b_title)
    ax.plot([0.8, 1.0, 1.2], [5.45, 5.45, 5.45], 'o', markersize=5, color="#94A3B8")
    ax.text(5.0, 5.45, "ClipSearch — Multimodal Semantic Retrieval Studio (http://localhost:5173)",
            fontsize=8, ha='center', va='center', color="#475569", fontfamily='sans-serif')

    # Navigation / Header
    ax.text(0.9, 4.85, "ClipSearch", fontsize=11, fontweight='bold', color="#111827", va='center')
    ax.text(1.9, 4.85, "Semantic Image Retrieval", fontsize=8, color="#6B7280", va='center')
    
    # Add Images button in header
    btn_upload = patches.FancyBboxPatch((8.1, 4.65), 1.2, 0.4, boxstyle="round,pad=0.05", facecolor="#111827", edgecolor="#111827")
    ax.add_patch(btn_upload)
    ax.text(8.7, 4.85, "+ Add Images", fontsize=7.5, fontweight='bold', color="white", ha='center', va='center')

    # Search Bar
    b_search = patches.FancyBboxPatch((0.9, 3.9), 8.2, 0.55, boxstyle="round,pad=0.08", facecolor="#FFFFFF", edgecolor="#E5E7EB", linewidth=1.2)
    ax.add_patch(b_search)
    ax.text(1.2, 4.17, "sunset over mountains", fontsize=9, color="#111827", va='center')
    ax.text(8.8, 4.17, "Press / to search", fontsize=7.5, color="#9CA3AF", ha='right', va='center')

    # Filter Bar Segmented Pills
    pills = ["All (6,365)", "Screenshots (736)", "Curated Photos (1,051)", "COCO Benchmark (5,000)"]
    start_x = 0.9
    for idx, pill_text in enumerate(pills):
        is_active = (idx == 0)
        bg = "#111827" if is_active else "#FFFFFF"
        fg = "white" if is_active else "#4B5563"
        border = "#111827" if is_active else "#E5E7EB"
        w_pill = 1.8
        p_box = patches.FancyBboxPatch((start_x, 3.3), w_pill, 0.35, boxstyle="round,pad=0.05", facecolor=bg, edgecolor=border, linewidth=1.0)
        ax.add_patch(p_box)
        ax.text(start_x + w_pill/2, 3.47, pill_text, fontsize=7, fontweight='bold' if is_active else 'normal', color=fg, ha='center', va='center')
        start_x += w_pill + 0.15

    # Density toggles on right
    ax.text(8.9, 3.47, "Layout: 1  2  3", fontsize=7.5, color="#6B7280", ha='right', va='center')

    # Gallery Cards (Result Grid)
    card_colors = ["#F3F4F6", "#F3F4F6", "#F3F4F6", "#F3F4F6"]
    scores = ["0.884", "0.852", "0.839", "0.817"]
    labels = ["alpine_sunset.jpg", "dusk_peaks.png", "orange_twilight.jpg", "horizon_snow.jpg"]
    card_w, card_h = 1.9, 2.3
    for idx in range(4):
        cx = 0.9 + idx * 2.1
        cy = 0.7
        card_box = patches.FancyBboxPatch((cx, cy), card_w, card_h, boxstyle="round,pad=0.06", facecolor="white", edgecolor="#E5E7EB", linewidth=1.0)
        ax.add_patch(card_box)
        
        # Image area
        im_rect = patches.Rectangle((cx + 0.08, cy + 0.75), card_w - 0.16, 1.45, facecolor="#E2E8F0")
        ax.add_patch(im_rect)
        ax.text(cx + card_w/2, cy + 1.45, f"[ Photo {idx+1} ]", fontsize=8, color="#64748B", ha='center', va='center')
        
        # Match Badge
        badge = patches.FancyBboxPatch((cx + 0.12, cy + 1.85), 0.7, 0.25, boxstyle="round,pad=0.03", facecolor="#F1F5F9", edgecolor="#CBD5E1")
        ax.add_patch(badge)
        ax.text(cx + 0.47, cy + 1.97, f"{scores[idx]}", fontsize=6.5, fontweight='bold', color="#1E293B", ha='center', va='center')

        # Caption
        ax.text(cx + 0.1, cy + 0.45, labels[idx], fontsize=7, fontweight='bold', color="#111827")
        ax.text(cx + 0.1, cy + 0.22, "1920x1080 • 1.4 MB", fontsize=6.5, color="#6B7280")

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig4_2_ui_workspace.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig4_2_ui_workspace.png")

# -------------------------------------------------------------
# 7. Figure 5.1: Recall@K Performance Curves
# -------------------------------------------------------------
def gen_fig5_1():
    k_vals = ["Recall@1", "Recall@5", "Recall@10"]
    x = np.arange(len(k_vals))
    
    vit32_scores = [0.52, 0.68, 0.79]
    vit16_scores = [0.82, 0.94, 0.97]
    prd_targets  = [0.40, 0.60, 0.75]

    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=300)
    
    # Plot PRD target line
    ax.plot(x, prd_targets, 'k--', label='PRD Target Specification', linewidth=1.5, alpha=0.7)

    # Plot Model curves
    ax.plot(x, vit32_scores, 'o-', color='#DC2626', label='ViT-B-32 Baseline (laion2b)', linewidth=2.0, markersize=8)
    ax.plot(x, vit16_scores, 's-', color='#16A34A', label='ViT-B-16 Hybrid Engine (openai + FTS5)', linewidth=2.5, markersize=8)

    # Annotations
    for i in range(len(x)):
        ax.annotate(f"{vit32_scores[i]:.2f}", (x[i], vit32_scores[i] - 0.05), ha='center', fontsize=9, color='#DC2626', fontweight='bold')
        ax.annotate(f"{vit16_scores[i]:.2f}", (x[i], vit16_scores[i] + 0.03), ha='center', fontsize=9, color='#16A34A', fontweight='bold')

    ax.set_xticks(x)
    ax.set_xticklabels(k_vals, fontsize=10.5, fontweight='bold')
    ax.set_ylabel("Retrieval Accuracy Score", fontsize=11, fontweight='bold')
    ax.set_title("Figure 5.1: Recall@K Comparison Across Evaluation Benchmark", fontsize=11, fontweight='bold', pad=12)
    ax.set_ylim(0.2, 1.08)
    ax.grid(True, linestyle=':', alpha=0.6)
    ax.legend(loc='lower right', frameon=True, facecolor='white', edgecolor='#CBD5E1', fontsize=9)

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig5_1_recall_curves.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig5_1_recall_curves.png")

# -------------------------------------------------------------
# 8. Figure 5.2: Query Latency Distribution
# -------------------------------------------------------------
def gen_fig5_2():
    stages = [
        "1. Text Tokenization\n(BPE 77 Tokens)",
        "2. Text Forward Pass\n(CLIP ViT-B-16 FP16)",
        "3. Vector Dot Product\n(NumPy M @ q)",
        "4. FTS5 OCR Scan\n(SQLite Lexical)",
        "5. RRF Fusion & Sort\n(Candidate Union)",
        "6. SQLite Metadata Join\n(Primary Key Fetch)",
    ]
    mean_latencies = [0.42, 9.80, 0.85, 1.20, 0.35, 1.10]
    p95_latencies  = [0.65, 12.10, 1.15, 1.80, 0.50, 1.30]
    
    y = np.arange(len(stages))
    height = 0.35

    fig, ax = plt.subplots(figsize=(8.0, 4.4), dpi=300)
    
    rects1 = ax.barh(y - height/2, mean_latencies, height, label='Mean Latency (ms)', color='#38BDF8', edgecolor='#0284C7')
    rects2 = ax.barh(y + height/2, p95_latencies,  height, label='p95 Latency (ms)',  color='#1E40AF', edgecolor='#0F172A')

    # Add values at the end of bars
    for rect in rects2:
        w = rect.get_width()
        ax.annotate(f"{w:.2f} ms", (w + 0.2, rect.get_y() + rect.get_height()/2),
                    va='center', fontsize=8, color='#0F172A', fontweight='bold')

    ax.set_yticks(y)
    ax.set_yticklabels(stages, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("Latency in Milliseconds (ms)", fontsize=10.5, fontweight='bold')
    ax.set_title("Figure 5.2: Execution Latency Breakdown by Pipeline Stage (Total p95: 17.50 ms)", fontsize=11, fontweight='bold', pad=12)
    ax.set_xlim(0, 14.5)
    ax.grid(True, axis='x', linestyle=':', alpha=0.6)
    ax.legend(loc='lower right', frameon=True, facecolor='white', edgecolor='#CBD5E1', fontsize=9)

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig5_2_latency_distribution.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig5_2_latency_distribution.png")

if __name__ == "__main__":
    make_bw_logo()
    gen_fig1_1()
    gen_fig2_1()
    gen_fig3_1()
    gen_fig3_2()
    gen_fig4_1()
    gen_fig4_2()
    gen_fig5_1()
    gen_fig5_2()
    print("All figures successfully generated at 300 DPI!")
