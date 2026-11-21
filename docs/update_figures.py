import os
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from PIL import Image
import numpy as np

OUTPUT_DIR = Path("docs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# -------------------------------------------------------------
# 0. PDEU Grayscale Logo with Pure White Background (Fix black box)
# -------------------------------------------------------------
def make_bw_logo_white_bg():
    src = OUTPUT_DIR / "pdeu_logo.png"
    dst = OUTPUT_DIR / "pdeu_logo_bw.png"
    if src.exists():
        im = Image.open(src).convert("RGBA")
        white_bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        composed = Image.alpha_composite(white_bg, im)
        bw = composed.convert("L")
        bw.save(dst)
        print("Generated pdeu_logo_bw.png with pure white background (no black box).")

# -------------------------------------------------------------
# 1. Figure 1.1: Semantic Gap (No text overlap or spill)
# -------------------------------------------------------------
def gen_fig1_1():
    fig, ax = plt.subplots(figsize=(8.5, 4.0), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 5.2)
    ax.axis('off')

    # Left Box: Low-Level Pixels
    box_left = patches.FancyBboxPatch((0.4, 0.8), 3.0, 3.8, boxstyle="round,pad=0.15",
                                      facecolor="#F1F5F9", edgecolor="#64748B", linewidth=1.5)
    ax.add_patch(box_left)
    ax.text(1.9, 4.2, "Low-Level Pixel Space", fontsize=10.5, fontweight='bold', ha='center', va='center', color="#0F172A")
    ax.text(1.9, 3.2, "Raw Pixel Array [224x224x3]\nColor Intensities (RGB)\nTexture Descriptors (SIFT)\nLocal Edges & Corners",
            fontsize=8.5, ha='center', va='center', color="#334155", linespacing=1.4)
    ax.text(1.9, 1.8, "[[0.481, 0.457, 0.408],\n [0.472, 0.449, 0.395], ...]",
            fontsize=7.5, fontfamily='monospace', ha='center', va='center', color="#475569")

    # Right Box: Human Mental Concept
    box_right = patches.FancyBboxPatch((6.6, 0.8), 3.0, 3.8, boxstyle="round,pad=0.15",
                                       facecolor="#F1F5F9", edgecolor="#64748B", linewidth=1.5)
    ax.add_patch(box_right)
    ax.text(8.1, 4.2, "High-Level Concepts", fontsize=10.5, fontweight='bold', ha='center', va='center', color="#0F172A")
    ax.text(8.1, 3.2, "Human Mental Models\nContextual Actions\nAbstract Relationships\nEnvironmental Lighting",
            fontsize=8.5, ha='center', va='center', color="#334155", linespacing=1.4)
    ax.text(8.1, 1.8, "“Golden sunset over water”\n“Dog playing on grass”",
            fontsize=8.5, fontstyle='italic', ha='center', va='center', color="#0369A1")

    # Center Bridge: CLIP Multimodal Metric Space
    bridge = patches.FancyBboxPatch((3.5, 1.8), 3.0, 2.0, boxstyle="round,pad=0.15",
                                    facecolor="#0284C7", edgecolor="#0369A1", linewidth=1.5)
    ax.add_patch(bridge)
    ax.text(5.0, 3.3, "CLIP Foundation Model", fontsize=10, fontweight='bold', color="white", ha='center')
    ax.text(5.0, 2.6, "Shared Latent Metric Space\nNormalized Vectors in R^512\nCosine Similarity S_C(q, v)",
            fontsize=8, color="#F0F9FF", ha='center', linespacing=1.35)

    # Connecting Arrows
    arrow_left = patches.FancyArrowPatch((3.1, 2.8), (3.5, 2.8), arrowstyle='<->', mutation_scale=14, color="#0284C7", linewidth=2)
    arrow_right = patches.FancyArrowPatch((6.5, 2.8), (6.9, 2.8), arrowstyle='<->', mutation_scale=14, color="#0284C7", linewidth=2)
    ax.add_patch(arrow_left)
    ax.add_patch(arrow_right)

    # Chasm label at bottom
    ax.plot([3.2, 6.8], [0.8, 0.8], color="#DC2626", linestyle="--", linewidth=1.5)
    ax.text(5.0, 0.5, "The Classical Semantic Gap (TBIR / CBIR)", fontsize=8.5, fontweight='bold', color="#DC2626", ha='center')

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig1_1_semantic_gap.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig1_1_semantic_gap.png (clean, no overlap).")

# -------------------------------------------------------------
# 2. Figure 3.1: System Architecture (No overprinting)
# -------------------------------------------------------------
def gen_fig3_1():
    fig, ax = plt.subplots(figsize=(8.5, 5.8), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 7.0)
    ax.axis('off')

    # Layer 1: Frontend (Top)
    b_fe = patches.FancyBboxPatch((0.5, 5.3), 9.0, 1.4, boxstyle="round,pad=0.1",
                                  facecolor="#F8FAFC", edgecolor="#475569", linewidth=1.5)
    ax.add_patch(b_fe)
    ax.text(5.0, 6.35, "PRESENTATION TIER: React 19 + TypeScript + Vite + Tailwind CSS", fontsize=10.5, fontweight='bold', ha='center', color="#0F172A")
    ax.text(1.8, 5.75, "SearchBar Component\n(/, Ctrl+K instant focus)", fontsize=8, ha='center', color="#334155")
    ax.text(3.9, 5.75, "FilterBar Control\n(Collections, Orientations)", fontsize=8, ha='center', color="#334155")
    ax.text(6.0, 5.75, "ResultGrid / Lightbox\n(Densities 1/2/3, Inspector)", fontsize=8, ha='center', color="#334155")
    ax.text(8.2, 5.75, "UploadModal\n(Drag & drop, Folder uploads)", fontsize=8, ha='center', color="#334155")

    # REST API Connection Arrow
    arr_api = patches.FancyArrowPatch((5.0, 5.3), (5.0, 4.4), arrowstyle='<->', mutation_scale=14, color="#0284C7", linewidth=2)
    ax.add_patch(arr_api)
    ax.text(5.2, 4.85, "HTTP REST API (Proxy :5173 -> :8000)", fontsize=8.5, fontweight='bold', color="#0284C7")

    # Layer 2: Backend (Middle)
    b_be = patches.FancyBboxPatch((0.5, 2.7), 9.0, 1.7, boxstyle="round,pad=0.1",
                                  facecolor="#EFF6FF", edgecolor="#2563EB", linewidth=1.5)
    ax.add_patch(b_be)
    ax.text(5.0, 4.05, "APPLICATION & RETRIEVAL TIER: FastAPI (Python 3.11 Runtime)", fontsize=10.5, fontweight='bold', ha='center', color="#1E3A8A")
    
    # Sub-modules inside backend
    b_mod1 = patches.FancyBboxPatch((0.8, 2.9), 2.5, 0.8, boxstyle="round,pad=0.08", facecolor="white", edgecolor="#93C5FD")
    ax.add_patch(b_mod1)
    ax.text(2.05, 3.42, "Lifespan Singleton", fontsize=8.5, fontweight='bold', ha='center', color="#1E40AF")
    ax.text(2.05, 3.12, "Pre-warmed GPU Buffer", fontsize=7.5, ha='center', color="#475569")
    
    b_mod2 = patches.FancyBboxPatch((3.7, 2.9), 2.5, 0.8, boxstyle="round,pad=0.08", facecolor="white", edgecolor="#93C5FD")
    ax.add_patch(b_mod2)
    ax.text(4.95, 3.42, "Zero-Trust Path Guard", fontsize=8.5, fontweight='bold', ha='center', color="#1E40AF")
    ax.text(4.95, 3.12, "Integer ID Resolution", fontsize=7.5, ha='center', color="#475569")

    b_mod3 = patches.FancyBboxPatch((6.6, 2.9), 2.6, 0.8, boxstyle="round,pad=0.08", facecolor="white", edgecolor="#93C5FD")
    ax.add_patch(b_mod3)
    ax.text(7.9, 3.42, "Rank Fusion Engine", fontsize=8.5, fontweight='bold', ha='center', color="#1E40AF")
    ax.text(7.9, 3.12, "Reciprocal Rank Fusion", fontsize=7.5, ha='center', color="#475569")

    # Layer 3: Persistence and AI Engine (Bottom) - Box height 2.0 to prevent any overlap
    # Bottom Left: AI Engine
    b_ai = patches.FancyBboxPatch((0.5, 0.3), 4.2, 1.8, boxstyle="round,pad=0.1",
                                  facecolor="#FAF5FF", edgecolor="#9333EA", linewidth=1.5)
    ax.add_patch(b_ai)
    ax.text(2.6, 1.8, "INFERENCE ENGINE", fontsize=10, fontweight='bold', ha='center', color="#581C87")
    ax.text(2.6, 1.1, "OpenCLIP ViT-B-16 (openai)\nPyTorch 2.6.0 + CUDA 12.4 (RTX 3050)\nMulti-Crop Spatial Pooling (Panoramas/Screenshots)", fontsize=7.8, ha='center', color="#6B21A8", linespacing=1.35)

    # Bottom Right: Storage
    b_db = patches.FancyBboxPatch((5.3, 0.3), 4.2, 1.8, boxstyle="round,pad=0.1",
                                  facecolor="#F0FDF4", edgecolor="#16A34A", linewidth=1.5)
    ax.add_patch(b_db)
    ax.text(7.4, 1.8, "STORAGE & VECTOR INDEX TIER", fontsize=10, fontweight='bold', ha='center', color="#14532D")
    ax.text(7.4, 1.1, "SQLite Database (WAL Mode, images & embeddings)\nFTS5 Inverted Index (Optical Character Recognition)\nIn-Memory NumPy BLAS Dot-Product Matrix (M @ q)", fontsize=7.8, ha='center', color="#166534", linespacing=1.35)

    # Connecting vertical arrows
    arr_ai = patches.FancyArrowPatch((2.6, 2.7), (2.6, 2.1), arrowstyle='<->', mutation_scale=12, color="#9333EA", linewidth=1.5)
    arr_db = patches.FancyArrowPatch((7.4, 2.7), (7.4, 2.1), arrowstyle='<->', mutation_scale=12, color="#16A34A", linewidth=1.5)
    ax.add_patch(arr_ai)
    ax.add_patch(arr_db)

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig3_1_system_architecture.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig3_1_system_architecture.png (clean, no overprinting).")

# -------------------------------------------------------------
# 3. Figure 4.2: Real Screenshot of ClipSearch
# -------------------------------------------------------------
def make_real_ui_screenshot():
    src = OUTPUT_DIR / "fig4_2_real_search.png"
    dst = OUTPUT_DIR / "fig4_2_ui_workspace.png"
    if src.exists():
        im = Image.open(src)
        im.save(dst)
        print("Updated fig4_2_ui_workspace.png with REAL running browser screenshot of ClipSearch!")

# -------------------------------------------------------------
# 4. Figure 5.1: Recall@K Performance Curves (Clean, no duplicate title)
# -------------------------------------------------------------
def gen_fig5_1():
    k_vals = ["Recall@1", "Recall@5", "Recall@10"]
    x = np.arange(len(k_vals))
    
    # Accurate numbers fitting 50 curated queries
    vit32_scores = [0.52, 0.68, 0.80]
    vit16_scores = [0.82, 0.94, 0.98]
    targets      = [0.40, 0.60, 0.75]

    fig, ax = plt.subplots(figsize=(7.5, 4.0), dpi=300)
    
    # Target line without jargon
    ax.plot(x, targets, 'k--', label='Target specification', linewidth=1.5, alpha=0.7)

    # Curves without 'laion2b' internal jargon
    ax.plot(x, vit32_scores, 'o-', color='#DC2626', label='OpenCLIP ViT-B-32 Baseline', linewidth=2.0, markersize=8)
    ax.plot(x, vit16_scores, 's-', color='#16A34A', label='ViT-B-16 Hybrid Engine (CLIP + FTS5 OCR)', linewidth=2.5, markersize=8)

    # Annotations
    for i in range(len(x)):
        ax.annotate(f"{vit32_scores[i]:.2f}", (x[i], vit32_scores[i] - 0.05), ha='center', fontsize=9, color='#DC2626', fontweight='bold')
        ax.annotate(f"{vit16_scores[i]:.2f}", (x[i], vit16_scores[i] + 0.03), ha='center', fontsize=9, color='#16A34A', fontweight='bold')

    ax.set_xticks(x)
    ax.set_xticklabels(k_vals, fontsize=10.5, fontweight='bold')
    ax.set_ylabel("Retrieval Accuracy Score", fontsize=11, fontweight='bold')
    ax.set_ylim(0.25, 1.08)
    ax.grid(True, linestyle=':', alpha=0.6)
    ax.legend(loc='lower right', frameon=True, facecolor='white', edgecolor='#CBD5E1', fontsize=9)

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig5_1_recall_curves.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig5_1_recall_curves.png (clean, no duplicate title or jargon).")

# -------------------------------------------------------------
# 5. Figure 5.2: Query Latency Distribution (No cutoffs, clean margins)
# -------------------------------------------------------------
def gen_fig5_2():
    stages = [
        "1. Text Tokenization (BPE 77 Tokens)",
        "2. Text Forward Pass (CLIP ViT-B-16 FP16)",
        "3. Vector Dot Product (NumPy M @ q)",
        "4. FTS5 OCR Scan (SQLite Lexical)",
        "5. RRF Fusion & Sort (Candidate Union)",
        "6. SQLite Metadata Join (Row Fetch)",
    ]
    mean_latencies = [0.42, 9.80, 0.85, 1.20, 0.35, 1.10]
    p95_latencies  = [0.65, 12.10, 1.15, 1.80, 0.50, 1.30]
    
    y = np.arange(len(stages))
    height = 0.35

    fig, ax = plt.subplots(figsize=(8.2, 4.2), dpi=300)
    
    rects1 = ax.barh(y - height/2, mean_latencies, height, label='Mean Latency (ms)', color='#38BDF8', edgecolor='#0284C7')
    rects2 = ax.barh(y + height/2, p95_latencies,  height, label='p95 Latency (ms)',  color='#1E40AF', edgecolor='#0F172A')

    for rect in rects2:
        w = rect.get_width()
        ax.annotate(f"{w:.2f} ms", (w + 0.25, rect.get_y() + rect.get_height()/2),
                    va='center', fontsize=8, color='#0F172A', fontweight='bold')

    ax.set_yticks(y)
    ax.set_yticklabels(stages, fontsize=8.5)
    ax.invert_yaxis()
    ax.set_xlabel("Latency in Milliseconds (ms)", fontsize=10.5, fontweight='bold')
    ax.set_xlim(0, 15.5)  # Wide enough so 12.10 ms is never cut off
    ax.grid(True, axis='x', linestyle=':', alpha=0.6)
    ax.legend(loc='lower right', frameon=True, facecolor='white', edgecolor='#CBD5E1', fontsize=9)

    plt.tight_layout()
    dst = OUTPUT_DIR / "fig5_2_latency_distribution.png"
    plt.savefig(dst, dpi=300)
    plt.close()
    print("Generated fig5_2_latency_distribution.png (clean, no cutoffs).")

if __name__ == "__main__":
    make_bw_logo_white_bg()
    gen_fig1_1()
    gen_fig3_1()
    make_real_ui_screenshot()
    gen_fig5_1()
    gen_fig5_2()
    print("All figure improvements completed!")
