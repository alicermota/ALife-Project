import pygame
from core import Environment, DIRECTIONS, PARAMETERS, GRID_CELLS
from statistics import Statistics
from main import DEFAULTS

# ---- layout --------------------------------------------------------- #
CELL_SIZE = 25
WIDTH = 20
HEIGHT = 15
PANEL_W = 260
GRID_PX_W = WIDTH * CELL_SIZE
GRID_PX_H = HEIGHT * CELL_SIZE
SCREEN_WIDTH = GRID_PX_W + PANEL_W       # 760
SCREEN_HEIGHT = 600

# ---- colors --------------------------------------------------------- #
BG = (30, 30, 30)
PANEL_BG = (22, 22, 28)
GRID_LINE = (50, 50, 50)
FOOD_COLOR = (0, 255, 0)
PREY_COLOR = (0, 150, 255)
PREY_HEAD = (180, 220, 255)
PREDATOR_COLOR = (255, 60, 60)
TEXT = (220, 220, 225)
DIM = (140, 145, 155)
ACCENT = (120, 170, 255)
BEST_C = (255, 200, 80)
BTN = (55, 60, 72)
BTN_HOVER = (75, 82, 98)
BTN_GO = (40, 120, 80)
BTN_GO_HOVER = (55, 150, 100)
GRAPH_AVG = (120, 170, 255)
GRAPH_BEST = (255, 200, 80)

# Step used by the +/- buttons for each parameter.
STEP = {
    "starting_energy": 5, "predators": 1, "preys": 5, "food": 5,
    "energy_gain": 5, "movement_cost": 1, "hunger_limit": 1,
    "reproduction_probability": 0.05,
    "reproduction_cost": 1, "mutation_rate": 0.01, "max_zizoids": 10,
    "children": 1,
}


class Button:
    def __init__(self, rect, label, ident, color=BTN, hover=BTN_HOVER):
        self.rect = pygame.Rect(rect)
        self.label = label
        self.id = ident
        self.color = color
        self.hover = hover

    def draw(self, screen, font):
        mouse = pygame.mouse.get_pos()
        c = self.hover if self.rect.collidepoint(mouse) else self.color
        pygame.draw.rect(screen, c, self.rect, border_radius=5)
        txt = font.render(self.label, True, TEXT)
        screen.blit(txt, (self.rect.centerx - txt.get_width() // 2,
                          self.rect.centery - txt.get_height() // 2))

    def hit(self, pos):
        return self.rect.collidepoint(pos)


def fmt(value, ptype):
    return f"{value:.2f}" if ptype is float else str(int(value))


def clamp(name, value):
    spec = PARAMETERS[name]
    lo, hi = spec["min"], spec["max"]
    value = max(lo, min(hi, value))
    if spec["type"] is float:
        return round(value, 2)
    return int(round(value))


# -------------------------------------------------------------------- #
#  Settings screen
# -------------------------------------------------------------------- #
def build_settings_buttons(params):
    buttons = []
    y = 70
    for name in PARAMETERS:
        buttons.append(Button((470, y - 2, 30, 26), "-", ("dec", name)))
        buttons.append(Button((600, y - 2, 30, 26), "+", ("inc", name)))
        y += 34
    buttons.append(Button((470, y + 8, 160, 34), "Randomize", ("random", None)))
    buttons.append(Button((30, y + 8, 200, 40), "START  >",
                          ("start", None), BTN_GO, BTN_GO_HOVER))
    return buttons, y


def value_rect(y):
    return pygame.Rect(510, y - 3, 80, 27)


def draw_settings(screen, params, buttons, fonts, warning, active_param=None, edit_text=""):
    font, font_b, font_big = fonts
    screen.fill(BG)
    screen.blit(font_big.render("SIMULATION SETTINGS", True, ACCENT), (30, 22))

    y = 70
    for name, spec in PARAMETERS.items():
        screen.blit(font.render(spec["label"], True, TEXT), (30, y))
        bounds = font.render(f"[{spec['min']}..{spec['max']}]", True, DIM)
        screen.blit(bounds, (310, y))
        rect = value_rect(y)
        pygame.draw.rect(screen, (38, 42, 52), rect, border_radius=4)
        pygame.draw.rect(screen, ACCENT if name == active_param else GRID_LINE, rect, 1, border_radius=4)
        val = edit_text if name == active_param else fmt(params[name], spec["type"])
        vtxt = font_b.render(val, True, BEST_C)
        screen.blit(vtxt, (rect.centerx - vtxt.get_width() // 2, y - 1))
        y += 34

    for b in buttons:
        b.draw(screen, font_b)

    total = params["predators"] + params["preys"] + params["food"]
    info = f"Initial occupancy: {total} / {GRID_CELLS} cells"
    screen.blit(font.render(info, True, DIM if total <= GRID_CELLS else (255, 120, 120)),
                (30, y + 60))
    if warning:
        screen.blit(font.render(warning, True, (255, 120, 120)), (30, y + 82))


# -------------------------------------------------------------------- #
#  Simulation drawing
# -------------------------------------------------------------------- #
def draw_grid(screen):
    for x in range(WIDTH):
        for y in range(HEIGHT):
            pygame.draw.rect(screen, GRID_LINE,
                             (x * CELL_SIZE, y * CELL_SIZE, CELL_SIZE, CELL_SIZE), 1)


def draw_entities(screen, env):
    for (x, y) in env.food:
        pygame.draw.rect(screen, FOOD_COLOR,
                         (x * CELL_SIZE + 7, y * CELL_SIZE + 7, CELL_SIZE - 14, CELL_SIZE - 14))
    for pred in env.predators:
        pygame.draw.rect(screen, PREDATOR_COLOR,
                         (pred.x * CELL_SIZE + 2, pred.y * CELL_SIZE + 2, CELL_SIZE - 4, CELL_SIZE - 4))
    best, _, _ = env.best_median_worst()
    for prey in env.preys:
        cx = prey.x * CELL_SIZE + CELL_SIZE // 2
        cy = prey.y * CELL_SIZE + CELL_SIZE // 2
        r = CELL_SIZE // 3
        pygame.draw.circle(screen, PREY_COLOR, (cx, cy), r)
        dx, dy = DIRECTIONS[prey.facing]
        pygame.draw.circle(screen, PREY_HEAD, (cx + dx * r, cy + dy * r), 3)
        if prey is best:
            pygame.draw.circle(screen, BEST_C, (cx, cy), r + 2, 2)


def draw_sim_panel(screen, env, stats, fonts, paused, speed, buttons):
    font, font_b, font_big = fonts
    x0 = GRID_PX_W
    pygame.draw.rect(screen, PANEL_BG, (x0, 0, PANEL_W, SCREEN_HEIGHT))
    x, y = x0 + 14, 12

    def line(txt, f=font, color=TEXT, dy=2):
        nonlocal y
        screen.blit(f.render(txt, True, color), (x, y))
        y += f.get_height() + dy

    line("ZIZOIDS vs WSILOIDS", font_b, ACCENT)
    line(f"Generation: {env.time}", font_b)
    line("PAUSED" if paused else f"PLAYING - speed x{speed}", font, DIM)
    y += 4
    line(f"Zizoids : {stats.population} / {env.params['max_zizoids']}")
    line(f"Wsiloids: {len(env.predators)}")
    line(f"Food    : {len(env.food)}")
    y += 4
    line("Population ages:", font_b, ACCENT)
    line(f"  oldest  : {stats.best}", font, BEST_C)
    line(f"  average : {stats.average:.1f}")
    line(f"  youngest: {stats.worst}")
    y += 4

    line("Evolution:", font, DIM)
    gw, gh = PANEL_W - 28, 60
    rect = pygame.Rect(x, y, gw, gh)
    pygame.draw.rect(screen, (16, 16, 20), rect)
    pygame.draw.rect(screen, GRID_LINE, rect, 1)
    hist = stats.history
    if len(hist) >= 2:
        maxv = max(1, max(h[1] for h in hist))
        step = max(1, len(hist) // gw)
        sampled = hist[::step]

        def pts(idx):
            m = len(sampled)
            return [(x + int(i * (gw - 1) / max(1, m - 1)),
                     y + gh - int(s[idx] / maxv * (gh - 4)) - 2) for i, s in enumerate(sampled)]
        if len(sampled) >= 2:
            pygame.draw.lines(screen, GRAPH_BEST, False, pts(1), 1)
            pygame.draw.lines(screen, GRAPH_AVG, False, pts(2), 2)
    y += gh + 12

    gap = 6
    bw3 = (PANEL_W - 28 - gap * 2) // 3
    buttons[0].rect.update(x, y, bw3, 30)                       # Play
    buttons[1].rect.update(x + bw3 + gap, y, bw3, 30)           # Pause
    buttons[2].rect.update(x + (bw3 + gap) * 2, y, bw3, 30)     # Stop
    bw2 = (PANEL_W - 28 - gap) // 2
    buttons[3].rect.update(x, y + 38, bw2, 30)                  # Speed -
    buttons[4].rect.update(x + bw2 + gap, y + 38, bw2, 30)      # Speed +
    for b in buttons:
        b.draw(screen, font_b)


def draw_history_graph(screen, stats, rect):
    pygame.draw.rect(screen, (16, 16, 20), rect)
    pygame.draw.rect(screen, GRID_LINE, rect, 1)
    if len(stats.history) < 2:
        return
    maxv = max(1, max(max(row[1], row[3]) for row in stats.history))
    sampled = stats.history[::max(1, len(stats.history) // rect.width)]

    def points(index):
        count = len(sampled)
        return [
            (
                rect.x + int(i * (rect.width - 1) / max(1, count - 1)),
                rect.bottom - int(row[index] / maxv * (rect.height - 4)) - 2,
            )
            for i, row in enumerate(sampled)
        ]

    pygame.draw.lines(screen, GRAPH_BEST, False, points(1), 2)
    pygame.draw.lines(screen, GRAPH_AVG, False, points(3), 2)


def draw_results_panel(screen, rect, title, font_b):
    pygame.draw.rect(screen, PANEL_BG, rect, border_radius=6)
    pygame.draw.rect(screen, GRID_LINE, rect, 1, border_radius=6)
    screen.blit(font_b.render(title, True, ACCENT), (rect.x + 10, rect.y + 7))


def fit_text(font, text, max_width):
    """Shorten labels that would otherwise escape their result panel."""
    if font.size(text)[0] <= max_width:
        return text
    suffix = "..."
    while text and font.size(text + suffix)[0] > max_width:
        text = text[:-1]
    return text + suffix


def draw_result_rows(screen, rect, rows, font):
    y = rect.y + 29
    for label, value in rows:
        label = fit_text(font, label, rect.width - 95)
        screen.blit(font.render(label, True, DIM), (rect.x + 10, y))
        rendered_value = font.render(fit_text(font, str(value), 80), True, TEXT)
        screen.blit(rendered_value, (rect.right - rendered_value.get_width() - 10, y))
        y += 16


def draw_genome_preview(screen, rect, previews, font, font_b):
    draw_results_panel(screen, rect, "Genome Preview: first 4 weights", font_b)
    if not previews:
        screen.blit(font.render("No surviving final genomes", True, DIM),
                    (rect.x + 10, rect.y + 31))
        return

    y = rect.y + 29
    for preview in previews:
        heading = f"{preview['label']} (age {preview['age']})"
        screen.blit(font.render(heading, True, BEST_C), (rect.x + 10, y))
        weights = " ".join(f"{weight:+.2f}" for weight in preview["weights"])
        weights = fit_text(font, weights, rect.width - 20)
        screen.blit(font.render(weights, True, TEXT), (rect.x + 10, y + 15))
        y += 30


def draw_results(screen, summary, stats, fonts, buttons):
    font, font_b, font_big = fonts
    screen.fill(BG)
    margin, gap = 24, 10
    content_width = SCREEN_WIDTH - margin * 2
    half_width = (content_width - gap) // 2

    screen.blit(font_big.render("SIMULATION RESULTS", True, ACCENT), (margin, 14))
    reasons = {
        "extinction": "Extinction",
        "success": "Good results achieved",
        "manual": "Stopped manually",
    }
    reason = reasons.get(summary["stop_reason"], summary["stop_reason"])
    screen.blit(font_b.render(f"Finished: {reason}", True, BEST_C), (margin, 38))

    run_rect = pygame.Rect(margin, 65, half_width, 126)
    performance_rect = pygame.Rect(run_rect.right + gap, 65, half_width, 126)
    draw_results_panel(screen, run_rect, "Run Summary", font_b)
    draw_results_panel(screen, performance_rect, "Performance", font_b)
    draw_result_rows(screen, run_rect, [
        ("Generations", summary["generations"]),
        ("Initial population", summary["initial_population"]),
        ("Final population", summary["final_population"]),
        ("Peak population", summary["peak_population"]),
        ("Births", summary["births"]),
        ("Reproduction events", summary["reproduction_events"]),
    ], font)
    draw_result_rows(screen, performance_rect, [
        ("Movement attempts", summary["movement_attempts"]),
        ("Successful movements", summary["successful_movements"]),
        ("Movement success rate", f"{summary['movement_rate'] * 100:.1f}%"),
        ("Food eaten", summary["food_eaten"]),
        ("Predator deaths", summary["predator_deaths"]),
        ("Starvation deaths", summary["starvation_deaths"]),
    ], font)

    ages_rect = pygame.Rect(margin, 201, half_width, 76)
    actions_rect = pygame.Rect(ages_rect.right + gap, 201, half_width, 76)
    draw_results_panel(screen, ages_rect, "Age Summary", font_b)
    age_items = [
        ("Oldest ever", summary["best_ever_age"]),
        ("Final oldest", summary["final_best_age"]),
        ("Final average", f"{summary['final_average_age']:.1f}"),
        ("Final youngest", summary["final_worst_age"]),
    ]
    age_column_width = (ages_rect.width - 20) // 2
    for index, (label, value) in enumerate(age_items):
        x = ages_rect.x + 10 + (index % 2) * age_column_width
        y = ages_rect.y + 29 + (index // 2) * 18
        screen.blit(font.render(label, True, DIM), (x, y))
        rendered_value = font.render(fit_text(font, str(value), 42), True, TEXT)
        screen.blit(rendered_value, (x + age_column_width - rendered_value.get_width() - 8, y))

    draw_results_panel(screen, actions_rect, "Neural Action Distribution", font_b)
    action_labels = ("FR", "FL", "FWD", "BACK", "ROT", "STAY")
    action_width = (actions_rect.width - 20) // len(action_labels)
    for index, (label, count) in enumerate(zip(action_labels, summary["action_counts"])):
        center_x = actions_rect.x + 10 + index * action_width + action_width // 2
        rendered_label = font.render(label, True, DIM)
        rendered_count = font.render(fit_text(font, str(count), action_width - 4), True, TEXT)
        screen.blit(rendered_label, (center_x - rendered_label.get_width() // 2, actions_rect.y + 29))
        screen.blit(rendered_count, (center_x - rendered_count.get_width() // 2, actions_rect.y + 47))

    graph_rect = pygame.Rect(margin, 287, content_width, 100)
    draw_results_panel(screen, graph_rect, "Evolution: oldest age / population", font_b)
    draw_history_graph(screen, stats, pygame.Rect(
        graph_rect.x + 10, graph_rect.y + 29, graph_rect.width - 20, graph_rect.height - 39
    ))

    params_width = 400
    params_rect = pygame.Rect(margin, 397, params_width, 126)
    genomes_rect = pygame.Rect(params_rect.right + gap, 397,
                               content_width - params_width - gap, 126)
    draw_results_panel(screen, params_rect, "Simulation Parameters", font_b)
    columns = 2
    column_width = (params_rect.width - 20) // columns
    for index, (name, value) in enumerate(summary["parameters"].items()):
        column = index % columns
        row = index // columns
        x = params_rect.x + 10 + column * column_width
        y = params_rect.y + 29 + row * 15
        label = PARAMETERS.get(name, {}).get("label", name.replace("_", " ").title())
        label = fit_text(font, label, column_width - 65)
        screen.blit(font.render(label, True, DIM), (x, y))
        rendered_value = font.render(fit_text(font, str(value), 55), True, TEXT)
        screen.blit(rendered_value, (x + column_width - rendered_value.get_width() - 10, y))
    draw_genome_preview(screen, genomes_rect, summary["genome_preview"], font, font_b)

    labels = [("Run Again", "again"), ("Settings", "settings"), ("Quit", "quit")]
    button_width, button_gap = 160, 18
    group_width = button_width * len(labels) + button_gap * (len(labels) - 1)
    button_x = (SCREEN_WIDTH - group_width) // 2
    for index, (label, ident) in enumerate(labels):
        buttons[index].label = label
        buttons[index].id = (ident, None)
        buttons[index].rect.update(button_x + index * (button_width + button_gap),
                                   SCREEN_HEIGHT - 52, button_width, 32)
        buttons[index].draw(screen, font_b)


# -------------------------------------------------------------------- #
#  Main loop (state machine: settings -> running -> results)
# -------------------------------------------------------------------- #
def run_simulation():
    """Run the interface as three screens: settings, simulation, and results."""
    pygame.init()
    screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
    pygame.display.set_caption("ALIFE Simulation - Zizoids vs Wsiloids")
    clock = pygame.time.Clock()
    fonts = (
        pygame.font.SysFont("consolas,menlo,monospace", 14),
        pygame.font.SysFont("consolas,menlo,monospace", 15, bold=True),
        pygame.font.SysFont("consolas,menlo,monospace", 18, bold=True),
    )

    state = "settings"
    params = dict(DEFAULTS)
    warning = ""
    set_buttons, _ = build_settings_buttons(params)

    sim_buttons = [
        Button((0, 0, 0, 0), "Play", ("play", None), BTN_GO, BTN_GO_HOVER),
        Button((0, 0, 0, 0), "Pause", ("pause", None)),
        Button((0, 0, 0, 0), "Stop", ("stop", None)),
        Button((0, 0, 0, 0), "Speed -", ("slower", None)),
        Button((0, 0, 0, 0), "Speed +", ("faster", None)),
    ]
    result_buttons = [
        Button((0, 0, 0, 0), "", ("again", None), BTN_GO, BTN_GO_HOVER),
        Button((0, 0, 0, 0), "", ("settings", None)),
        Button((0, 0, 0, 0), "", ("quit", None)),
    ]
    env = stats = None
    summary = None
    paused = False
    speed = 10
    active_param = None
    edit_text = ""

    def commit_parameter():
        nonlocal active_param, edit_text, warning
        if active_param is None:
            return
        try:
            spec = PARAMETERS[active_param]
            params[active_param] = clamp(active_param, spec["type"](edit_text))
            warning = ""
        except ValueError:
            warning = f"Invalid value for {PARAMETERS[active_param]['label']}."
        active_param = None
        edit_text = ""

    def finish_run(reason):
        nonlocal state, summary
        # Preserve the final world values before switching to the results page.
        if not stats.history or stats.history[-1][0] != env.time:
            stats.update(env.preys, env.time)
        summary = stats.result_summary(env, reason)
        state = "results"

    running = True
    while running:
        clock.tick(speed if state == "running" else 30)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False

            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_q, pygame.K_ESCAPE) and active_param is None:
                running = False

            elif state == "settings" and event.type == pygame.KEYDOWN and active_param is not None:
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    commit_parameter()
                elif event.key == pygame.K_ESCAPE:
                    active_param, edit_text = None, ""
                elif event.key == pygame.K_BACKSPACE:
                    edit_text = edit_text[:-1]
                elif event.unicode in "0123456789.-":
                    edit_text += event.unicode

            elif state == "running" and event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_PERIOD:
                    speed = min(60, speed + 5)
                elif event.key == pygame.K_COMMA:
                    speed = max(1, speed - 5)
                elif event.key == pygame.K_r:
                    state, env, stats = "settings", None, None

            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                pos = event.pos
                if state == "settings":
                    selected = None
                    y = 70
                    for name in PARAMETERS:
                        if value_rect(y).collidepoint(pos):
                            selected = name
                            break
                        y += 34
                    if selected is not None:
                        commit_parameter()
                        active_param = selected
                        edit_text = ""
                        continue
                    commit_parameter()
                    for b in set_buttons:
                        if not b.hit(pos):
                            continue
                        kind, name = b.id
                        if kind == "dec":
                            params[name] = clamp(name, params[name] - STEP[name])
                        elif kind == "inc":
                            params[name] = clamp(name, params[name] + STEP[name])
                        elif kind == "random":
                            params = build_parameters_random()
                        elif kind == "start":
                            try:
                                env = Environment(params)
                                stats = Statistics()
                                paused, speed, warning = False, 10, ""
                                state = "running"
                            except ValueError as e:
                                warning = str(e)
                elif state == "running":
                    for b in sim_buttons:
                        if not b.hit(pos):
                            continue
                        kind, _ = b.id
                        if kind == "play":
                            paused = False
                        elif kind == "pause":
                            paused = True
                        elif kind == "stop":
                            finish_run("manual")
                        elif kind == "slower":
                            speed = max(1, speed - 5)
                        elif kind == "faster":
                            speed = min(60, speed + 5)
                elif state == "results":
                    for b in result_buttons:
                        if not b.hit(pos):
                            continue
                        kind, _ = b.id
                        if kind == "again":
                            env = Environment(params)
                            stats = Statistics()
                            paused, speed, summary = False, 10, None
                            state = "running"
                        elif kind == "settings":
                            state, env, stats, summary = "settings", None, None, None
                        elif kind == "quit":
                            running = False

        # Only the running state changes the world. Pausing and results merely
        # redraw existing data, so stopping never destroys the final snapshot.
        # ---- update + draw ----
        if state == "settings":
            draw_settings(screen, params, set_buttons, fonts, warning, active_param, edit_text)
        elif state == "running":
            if not paused and env.preys:
                env.step()
                stats.update(env.preys, env.time)
                if not env.preys:
                    finish_run("extinction")
                elif env.good_results_achieved():
                    finish_run("success")
            screen.fill(BG)
            draw_grid(screen)
            draw_entities(screen, env)
            draw_sim_panel(screen, env, stats, fonts, paused, speed, sim_buttons)
        else:
            draw_results(screen, summary, stats, fonts, result_buttons)

        pygame.display.flip()

    pygame.quit()


def build_parameters_random():
    """Randomize all parameters within their explicit minimums and maximums."""
    from core import build_parameters
    return build_parameters(randomize=True)


if __name__ == "__main__":
    run_simulation()
