"""
Variable Fractal Explorer v0.1
Starts with a nice Mandelbrot view.
Smooth interaction mode: low iterations while moving/zooming, high quality when idle.

Controls:
  Mouse Wheel     : Zoom in/out
  Mouse Drag      : Pan
  SPACE           : Toggle auto-orbit (Julia mode)
  Arrow Keys      : Adjust c (Julia mode)
  M               : Toggle Mandelbrot / Julia mode
  C               : Change colour palette
  + / -           : Increase / decrease power
  Page Up / Down  : Increase / decrease max iterations
  R               : Reset view
  ESC             : Quit
"""

import pygame
import numpy as np
import time

# Window
WIDTH, HEIGHT = 900, 700

# Default fractal parameters
DEFAULT_CENTER_X = -0.5
DEFAULT_CENTER_Y = 0.0
DEFAULT_ZOOM = 0.0035
DEFAULT_POWER = 2.0
DEFAULT_MAX_ITER = 500
LOW_QUALITY_ITER = 60          # Iterations used during movement/zoom
FAST_WIDTH = 450
FAST_HEIGHT = 350
IDLE_TIME = 2.0                # Seconds of no input before high quality

# Colour palettes
PALETTES = [
    {"name": "Electric",    "freq": 0.12, "phase": (0, 2, 4)},
    {"name": "Fire",        "freq": 0.10, "phase": (0, 1, 3)},
    {"name": "Ocean",       "freq": 0.14, "phase": (4, 2, 0)},
    {"name": "Psychedelic", "freq": 0.18, "phase": (1, 3, 5)},
    {"name": "Rainbow",     "freq": 0.09, "phase": (0, 2.2, 4.4)},
]


def compute_fractal(render_width, render_height, logical_width, logical_height, cx, cy, zoom, c_real, c_imag, power, max_iter, palette, mode):
    """Compute the fractal using numpy vectorisation.
    render_width/height = actual pixels to compute
    logical_width/height = full resolution used for correct coordinate mapping
    """
    # Always use logical (full) resolution for correct world coordinates
    x = np.linspace(cx - logical_width * zoom / 2, cx + logical_width * zoom / 2, render_width)
    y = np.linspace(cy - logical_height * zoom / 2, cy + logical_height * zoom / 2, render_height)
    X, Y = np.meshgrid(x, y)
    Z = X + 1j * Y

    if mode == "julia":
        C = np.full_like(Z, complex(c_real, c_imag))
    else:
        C = Z.copy()
        Z = np.zeros_like(Z, dtype=complex)

    img = np.zeros((render_height, render_width, 3), dtype=np.uint8)
    mask = np.ones_like(Z, dtype=bool)

    for i in range(max_iter):
        Z[mask] = Z[mask] ** power + C[mask]
        escaped = mask & (np.abs(Z) > 4)

        if np.any(escaped):
            mu = i + 1 - np.log2(np.log(np.abs(Z[escaped])))
            r = (127.5 * (1 + np.sin(palette["freq"] * mu + palette["phase"][0]))).astype(np.uint8)
            g = (127.5 * (1 + np.sin(palette["freq"] * mu + palette["phase"][1]))).astype(np.uint8)
            b = (127.5 * (1 + np.sin(palette["freq"] * mu + palette["phase"][2]))).astype(np.uint8)
            img[escaped] = np.column_stack((r, g, b))
            mask = mask & ~escaped

    return img


# ==================== MAIN ====================
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Variable Fractal Explorer v0.1")
clock = pygame.time.Clock()
font = pygame.font.SysFont("consolas", 16)

# State
center_x = DEFAULT_CENTER_X
center_y = DEFAULT_CENTER_Y
zoom = DEFAULT_ZOOM
c_real = -0.7
c_imag = 0.35
power = DEFAULT_POWER
max_iter = DEFAULT_MAX_ITER
palette_idx = 0
mode = "mandelbrot"
auto_orbit = False
orbit_angle = 0.0

dragging = False
last_mouse_pos = (0, 0)
last_interaction_time = time.time()
running = True

while running:
    interacted = False

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        elif event.type == pygame.KEYDOWN:
            interacted = True
            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_r:
                center_x, center_y = DEFAULT_CENTER_X, DEFAULT_CENTER_Y
                zoom = DEFAULT_ZOOM
                c_real, c_imag = -0.7, 0.35
                power = DEFAULT_POWER
                max_iter = DEFAULT_MAX_ITER
                mode = "mandelbrot"
                auto_orbit = False
            elif event.key == pygame.K_SPACE:
                auto_orbit = not auto_orbit
            elif event.key == pygame.K_m:
                mode = "julia" if mode == "mandelbrot" else "mandelbrot"
                # Reset view to sensible defaults when switching modes
                if mode == "mandelbrot":
                    center_x, center_y = DEFAULT_CENTER_X, DEFAULT_CENTER_Y
                    zoom = DEFAULT_ZOOM
                else:
                    center_x, center_y = 0.0, 0.0
                    zoom = 0.008
                    c_real, c_imag = -0.7, 0.35
            elif event.key == pygame.K_c:
                palette_idx = (palette_idx + 1) % len(PALETTES)
            elif event.key == pygame.K_PLUS or event.key == pygame.K_EQUALS:
                power += 0.1
            elif event.key == pygame.K_MINUS:
                power = max(1.1, power - 0.1)
            elif event.key == pygame.K_PAGEUP:
                max_iter = min(2000, max_iter + 50)
            elif event.key == pygame.K_PAGEDOWN:
                max_iter = max(50, max_iter - 50)
            elif event.key == pygame.K_UP:
                c_imag += 0.02
            elif event.key == pygame.K_DOWN:
                c_imag -= 0.02
            elif event.key == pygame.K_LEFT:
                c_real -= 0.02
            elif event.key == pygame.K_RIGHT:
                c_real += 0.02

        elif event.type == pygame.MOUSEWHEEL:
            interacted = True
            mx, my = pygame.mouse.get_pos()
            world_x = center_x + (mx - WIDTH / 2) * zoom
            world_y = center_y + (my - HEIGHT / 2) * zoom
            factor = 0.75 if event.y > 0 else 1.33
            zoom *= factor
            center_x = world_x - (mx - WIDTH / 2) * zoom
            center_y = world_y - (my - HEIGHT / 2) * zoom

        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            interacted = True
            dragging = True
            last_mouse_pos = event.pos
        elif event.type == pygame.MOUSEBUTTONUP and event.button == 1:
            dragging = False
        elif event.type == pygame.MOUSEMOTION and dragging:
            interacted = True
            dx = (event.pos[0] - last_mouse_pos[0]) * zoom
            dy = (event.pos[1] - last_mouse_pos[1]) * zoom
            center_x -= dx
            center_y -= dy
            last_mouse_pos = event.pos

    if interacted:
        last_interaction_time = time.time()

    # Decide resolution and iteration count
    time_since_input = time.time() - last_interaction_time
    use_fast = time_since_input < IDLE_TIME

    current_iter = LOW_QUALITY_ITER if use_fast else max_iter
    render_w = FAST_WIDTH if use_fast else WIDTH
    render_h = FAST_HEIGHT if use_fast else HEIGHT

    # Auto orbit
    if auto_orbit and mode == "julia":
        orbit_angle += 0.015
        c_real = 0.3 * np.cos(orbit_angle)
        c_imag = 0.3 * np.sin(orbit_angle) + 0.4

    palette = PALETTES[palette_idx]

    # Render fractal
    img_array = compute_fractal(render_w, render_h, WIDTH, HEIGHT, center_x, center_y, zoom,
                                c_real, c_imag, power, current_iter, palette, mode)

    # Draw (scale up if using fast/low-res mode)
    surf = pygame.surfarray.make_surface(img_array.swapaxes(0, 1))
    if use_fast:
        surf = pygame.transform.scale(surf, (WIDTH, HEIGHT))
    screen.blit(surf, (0, 0))

    # HUD
    hud = [
        f"Mode: {mode.upper()}",
        f"c = {c_real:.3f} + {c_imag:.3f}i",
        f"Power: {power:.1f}",
        f"Iterations: {current_iter} / {max_iter}  {'(fast)' if use_fast else ''}",
        f"Zoom: {1/zoom:.2e}",
        f"Palette: {palette['name']}",
        f"Auto-orbit: {'ON' if auto_orbit else 'OFF'}",
    ]
    y = 8
    for line in hud:
        txt = font.render(line, True, (255, 255, 255))
        screen.blit(txt, (10, y))
        y += 20

    # Legend
    legend = "SPACE=orbit | Arrows=move c | M=mode | C=palette | +/-=power | PgUp/PgDn=iters | R=reset | ESC=quit"
    legend_txt = font.render(legend, True, (180, 180, 180))
    screen.blit(legend_txt, (10, HEIGHT - 26))

    pygame.display.flip()
    clock.tick(30)

pygame.quit()