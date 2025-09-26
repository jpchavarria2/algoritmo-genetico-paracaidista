import tkinter as tk
from tkinter import ttk
import random

# --- Constantes de la Simulación Física ---
GRAVITY = 9.81  # m/s^2
AIR_DENSITY = 1.225  # kg/m^3
TIME_STEP = 0.1  # s

# --- Propiedades del Paracaidista ---
MASS = 92  # kg
DRAG_COEFFICIENT_FREEFALL = 0.5
AREA_FREEFALL = 0.5  # m^2
DRAG_COEFFICIENT_PARACHUTE = 1.5
AREA_PARACHUTE = 28  # m^2

class ParachuteLandingSimulator:
    """Calcula la trayectoria y el error de aterrizaje para una altitud de apertura dada."""
    def __init__(self, initial_height, horizontal_wind, target_x):
        self.initial_height = initial_height
        self.horizontal_wind = horizontal_wind
        self.target_x = target_x

    def calculate_trajectory(self, open_altitude):
        y = self.initial_height
        x = 0
        vy = 0
        vx = self.horizontal_wind
        trajectory = [(x, y)]
        parachute_open = False

        while y > 0:
            if y <= open_altitude and not parachute_open:
                parachute_open = True

            drag_coeff = DRAG_COEFFICIENT_PARACHUTE if parachute_open else DRAG_COEFFICIENT_FREEFALL
            area = AREA_PARACHUTE if parachute_open else AREA_FREEFALL

            drag_force_y = 0.5 * AIR_DENSITY * vy**2 * drag_coeff * area
            drag_force_x = 0.5 * AIR_DENSITY * vx**2 * drag_coeff * area

            ay = (drag_force_y / MASS * (-1.0 if vy > 0 else 1.0)) - GRAVITY
            ax = - (drag_force_x / MASS) * (1 if vx > 0 else -1 if vx < 0 else 0)

            vy += ay * TIME_STEP
            vx += ax * TIME_STEP
            
            if self.horizontal_wind > 0 and vx < 0: vx = 0
            if self.horizontal_wind < 0 and vx > 0: vx = 0

            y += vy * TIME_STEP
            x += vx * TIME_STEP
            
            trajectory.append((x, y))

        landing_error = abs(x - self.target_x)
        crashed = not parachute_open # Se considera un 'crash' si nunca abrió el paracaídas
        return landing_error, trajectory, crashed

class ParachuteSimulator:
    """Implementa el algoritmo genético para encontrar la altitud óptima de apertura."""
    def __init__(self, population_size, mutation_rate, crossover_rate, simulator, max_height, max_generations, fitness_threshold):
        self.population_size = population_size
        self.mutation_rate = mutation_rate
        self.crossover_rate = crossover_rate
        self.simulator = simulator
        self.max_height = max_height
        self.max_generations = max_generations
        self.fitness_threshold = fitness_threshold
        self.elite_size = max(2, int(population_size * 0.05)) 
        self.population = self._initialize_population()
        self.generation = 0
        self.best_fitness_so_far = 0.0
        self.stagnation_counter = 0

    def _initialize_population(self):
        """Genera la población inicial con altitudes aleatorias."""
        return [random.uniform(100, self.max_height * 0.9) for _ in range(self.population_size)]

    def _calculate_fitness(self, individual_open_altitude):
        """Calcula la aptitud de un individuo basándose en el error de aterrizaje."""
        landing_error, _, _ = self.simulator.calculate_trajectory(individual_open_altitude)
        return 1.0 / (1.0 + landing_error**2)

    def _tournament_selection(self, fitness_scores):
        """Selecciona un padre usando selección por torneo."""
        i, j = random.sample(range(len(self.population)), 2)
        return self.population[i] if fitness_scores[i] > fitness_scores[j] else self.population[j]

    def _crossover(self, parent1, parent2):
        """Realiza un cruce aritmético para crear dos hijos."""
        alpha = random.random()
        child1 = alpha * parent1 + (1 - alpha) * parent2
        child2 = alpha * parent2 + (1 - alpha) * parent1
        return child1, child2

    def _mutate(self, individual):
        """Aplica una mutación adaptativa a un individuo."""
        STAGNATION_LIMIT = 3
        mutation_range = 50.0  # Rango de mutación estándar

        # --- Lógica de Mutación Adaptativa ---
        # 1. Si la solución es muy buena, se reduce el rango para ajustes finos.
        if self.best_fitness_so_far > 0.99:
            mutation_range = 0.5
        elif self.best_fitness_so_far > 0.95:
            mutation_range = 1.0
        
        # 2. Si el algoritmo está estancado, aumenta drásticamente el rango para escapar.
        if self.stagnation_counter > STAGNATION_LIMIT:
            mutation_range = 500.0

        if random.random() < self.mutation_rate:
            mutation = random.uniform(-mutation_range, mutation_range)
            mutated_individual = individual + mutation
            return max(50, min(mutated_individual, self.max_height))
        return individual

    def run_generation(self):
        """Ejecuta una generación completa del algoritmo genético."""
        # --- DEBUG: Imprimir tamaño de población inicial ---
        print(f"Generación {self.generation + 1} - Población al inicio: {len(self.population)}")

        fitness_scores = [self._calculate_fitness(ind) for ind in self.population]

        sorted_population = sorted(zip(self.population, fitness_scores), key=lambda x: x[1], reverse=True)
        best_individual, best_fitness = sorted_population[0]
        
        # Mecanismo anti-estancamiento
        if best_fitness > self.best_fitness_so_far:
            self.best_fitness_so_far = best_fitness
            self.stagnation_counter = 0
        else:
            self.stagnation_counter += 1
            
        elites = [ind for ind, score in sorted_population[:self.elite_size]]

        # --- Lógica de reproducción robusta para mantener el tamaño de la población ---
        next_generation = elites[:]
        while len(next_generation) < self.population_size:
            parent1 = self._tournament_selection(fitness_scores)
            parent2 = self._tournament_selection(fitness_scores)

            if random.random() < self.crossover_rate:
                child1, child2 = self._crossover(parent1, parent2)
            else:
                child1, child2 = parent1, parent2 # Clonación

            next_generation.append(self._mutate(child1))
            if len(next_generation) < self.population_size:
                next_generation.append(self._mutate(child2))
        
        self.population = next_generation[:self.population_size] # Garantiza el tamaño exacto

        self.generation += 1
        
        # --- DEBUG: Imprimir tamaño de población final ---
        print(f"Generación {self.generation} - Población al final: {len(self.population)}")
        
        stop_reason = None
        if self.stagnation_counter >= 4:
            stop_reason = "stagnation"
        elif best_fitness >= self.fitness_threshold:
            stop_reason = "convergence"
        elif self.generation >= self.max_generations:
            stop_reason = "max_generations"
        
        return best_individual, best_fitness, stop_reason, self.stagnation_counter

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Algoritmo Genético de Aterrizaje de Paracaidista")
        self.state('zoomed')
        self.configure(bg="#f0f0f0")

        self.style = ttk.Style(self)
        self.style.theme_use("clam")

        self.is_running = False
        self._after_id = None
        self.animation_frame = 0
        self.max_animation_frames = 0
        self.individuals_to_animate = [] # Única lista para todos los individuos
        
        self.min_x, self.max_x = 0, 0
        self.scale_x, self.scale_y = 1, 1

        self._setup_ui()
        self.reset_simulation()

    def _setup_ui(self):
        main_frame = ttk.Frame(self, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        controls_frame = ttk.Frame(main_frame, width=350, padding="10")
        controls_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        controls_frame.pack_propagate(False)

        self.canvas = tk.Canvas(main_frame, bg="lightblue")
        self.canvas.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda e: self._draw_static_scene())

        ga_frame = ttk.LabelFrame(controls_frame, text="Parámetros del Algoritmo", padding="10")
        ga_frame.pack(fill=tk.X, pady=(0, 10))

        self.pop_size_var = tk.IntVar(value=50)
        self.mutation_rate_var = tk.DoubleVar(value=0.1)
        self.crossover_rate_var = tk.DoubleVar(value=0.8)
        self.max_gen_var = tk.IntVar(value=100)
        self.fitness_thresh_var = tk.DoubleVar(value=0.999)

        self._create_slider(ga_frame, "Tamaño Población:", self.pop_size_var, 10, 100)
        self._create_slider(ga_frame, "Tasa de Mutación:", self.mutation_rate_var, 0.0, 1.0, is_percent=True)
        self._create_slider(ga_frame, "Tasa de Cruce:", self.crossover_rate_var, 0.0, 1.0, is_percent=True)
        self._create_slider(ga_frame, "Max Generaciones:", self.max_gen_var, 10, 500)
        self._create_slider(ga_frame, "Umbral de Aptitud:", self.fitness_thresh_var, 0.95, 1.0, is_percent=True)

        sim_frame = ttk.LabelFrame(controls_frame, text="Parámetros de Simulación", padding="10")
        sim_frame.pack(fill=tk.X, pady=10)

        self.height_var = tk.IntVar(value=900)
        self.wind_var = tk.IntVar(value=20)
        self.target_var = tk.IntVar(value=150)

        self._create_slider(sim_frame, "Altura Inicial (m):", self.height_var, 500, 1500)
        self._create_slider(sim_frame, "Viento (m/s):", self.wind_var, -30, 30)
        self._create_slider(sim_frame, "Objetivo (m):", self.target_var, 100, 250)

        anim_frame = ttk.LabelFrame(controls_frame, text="Control de Velocidad", padding="10")
        anim_frame.pack(fill=tk.X, pady=10)

        self.animation_speed_var = tk.IntVar(value=5)
        self._create_slider(anim_frame, "Velocidad de Animación:", self.animation_speed_var, 1, 10)

        info_frame = ttk.LabelFrame(controls_frame, text="Datos de la Simulación", padding="10")
        info_frame.pack(fill=tk.X, pady=10)

        self.generation_label = self._create_info_label(info_frame, "Generación:", "0")
        self.fitness_label = self._create_info_label(info_frame, "Mejor Aptitud:", "0.0")
        self.altitude_label = self._create_info_label(info_frame, "Alt. Óptima (m):", "0.0")
        self.error_label = self._create_info_label(info_frame, "Error Aterrizaje (m):", "0.0")
        self.status_label = self._create_info_label(info_frame, "Estado:", "Listo")
        self.stagnation_label = self._create_info_label(info_frame, "Estancamiento:", "0 gen.")


        buttons_frame = ttk.Frame(controls_frame, padding="10")
        buttons_frame.pack(fill=tk.X, side=tk.BOTTOM)

        self.start_button = ttk.Button(buttons_frame, text="Iniciar", command=self.start_simulation)
        self.start_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        self.stop_button = ttk.Button(buttons_frame, text="Pausar", command=self.pause_simulation, state=tk.DISABLED)
        self.stop_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

        self.reset_button = ttk.Button(buttons_frame, text="Reiniciar", command=self.reset_simulation)
        self.reset_button.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)

    def _create_slider(self, parent, text, variable, from_, to, is_percent=False):
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=5)
        label = ttk.Label(frame, text=text)
        label.pack(side=tk.LEFT, padx=(0, 5))
        value_label = ttk.Label(frame, width=8)

        if is_percent:
            slider_var = tk.DoubleVar(value=variable.get() * 100)
            
            def update_from_slider(v):
                variable.set(round(float(v) / 100, 4))
                value_label.config(text=f"{float(v):.1f}%")

            slider = ttk.Scale(frame, from_=from_*100, to=to*100, orient=tk.HORIZONTAL, variable=slider_var, command=update_from_slider)
            update_from_slider(slider_var.get())
        else:
            slider_var = variable
            def update_label(v):
                if isinstance(variable, tk.IntVar):
                    variable.set(int(float(v)))
                    value_label.config(text=str(variable.get()))
                else:
                    variable.set(round(float(v), 4))
                    value_label.config(text=f"{variable.get():.4f}")
            
            slider = ttk.Scale(frame, from_=from_, to=to, orient=tk.HORIZONTAL, variable=slider_var, command=update_label)
            update_label(slider_var.get())
        
        value_label.pack(side=tk.RIGHT)
        slider.pack(fill=tk.X, expand=True, padx=5)


    def _create_info_label(self, parent, text, value_text):
        frame = ttk.Frame(parent)
        frame.pack(fill=tk.X, pady=2)
        label = ttk.Label(frame, text=text, anchor="w")
        label.pack(side=tk.LEFT)
        value_label = ttk.Label(frame, text=value_text, anchor="e", font=("Helvetica", 10, "bold"))
        value_label.pack(side=tk.RIGHT)
        return value_label
    
    def _update_scaling_factors(self):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 2 or h < 2: return

        max_h = self.height_var.get()
        world_width = self.max_x - self.min_x
        if world_width == 0: world_width = 1

        self.scale_y = (h * 0.9) / max_h
        self.scale_x = w / world_width
    
    def _to_canvas_coords(self, x, y):
        h = self.canvas.winfo_height()
        cx = (x - self.min_x) * self.scale_x
        cy = (h * 0.9) - (y * self.scale_y)
        return cx, cy

    def _draw_paratrooper(self, x, y, is_open, is_best=True):
        if is_best:
            body_color, head_fill, parachute_color, outline_color, string_color = "#4a148c", "#ffccbc", "#fbc02d", "black", "black"
        else:
            body_color, head_fill, parachute_color, outline_color, string_color = "#a9a9a9", "#d3d3d3", "#c0c0c0", "#696969", "#696969"

        self.canvas.create_line(x, y - 15, x, y, fill=body_color, width=3)
        self.canvas.create_line(x - 7, y - 10, x + 7, y - 10, fill=body_color, width=3)
        self.canvas.create_line(x, y, x - 5, y + 10, fill=body_color, width=3)
        self.canvas.create_line(x, y, x + 5, y + 10, fill=body_color, width=3)
        self.canvas.create_oval(x - 5, y - 25, x + 5, y - 15, fill=head_fill, outline=body_color)

        if is_open:
            self.canvas.create_arc(x - 25, y - 55, x + 25, y - 25, start=0, extent=180, fill= parachute_color, outline=outline_color, width=2)
            self.canvas.create_line(x - 2, y - 12, x - 22, y - 35, fill=string_color)
            self.canvas.create_line(x + 2, y - 12, x + 22, y - 35, fill=string_color)
            self.canvas.create_line(x, y - 12, x, y - 38, fill=string_color)

    def _draw_crash(self, x, y):
        """Dibuja una pequeña animación de impacto."""
        self.canvas.create_oval(x - 10, y - 5, x + 10, y + 5, fill="brown", outline="")
        self.canvas.create_line(x, y, x - 15, y - 15, fill="black", width=2)
        self.canvas.create_line(x, y, x + 15, y - 15, fill="black", width=2)
        self.canvas.create_line(x, y, x, y - 20, fill="black", width=2)


    def reset_simulation(self):
        self.is_running = False
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None

        self.simulator = ParachuteLandingSimulator(
            initial_height=self.height_var.get(),
            horizontal_wind=self.wind_var.get(),
            target_x=self.target_var.get()
        )
        self.ga = ParachuteSimulator(
            population_size=self.pop_size_var.get(),
            mutation_rate=self.mutation_rate_var.get(),
            crossover_rate=self.crossover_rate_var.get(),
            simulator=self.simulator,
            max_height=self.height_var.get(),
            max_generations=self.max_gen_var.get(),
            fitness_threshold=self.fitness_thresh_var.get()
        )
        self.generation_label.config(text="0")
        self.fitness_label.config(text="N/A")
        self.altitude_label.config(text="N/A")
        self.error_label.config(text="N/A")
        self.status_label.config(text="Listo")
        self.stagnation_label.config(text="0 gen.")
        
        self.animation_frame = 0
        self.max_animation_frames = 0
        self.individuals_to_animate = []
        
        self.start_button.config(state=tk.NORMAL, text="Iniciar")
        self.stop_button.config(state=tk.DISABLED, text="Pausar")
        self.reset_button.config(state=tk.NORMAL)
        
        self._draw_static_scene()

    def start_simulation(self):
        if self.is_running:
            return

        self.is_running = True
        
        # Si no es una reanudación, reinicia la simulación para tomar los valores de los sliders
        if self.ga.generation == 0 and self.animation_frame == 0:
            self.reset_simulation()
            self.is_running = True # reset_simulation lo pone en False
            self.prepare_animation_data() 
        
        self.status_label.config(text=f"Simulando")
        self.start_button.config(state=tk.DISABLED, text="Reanudar")
        self.stop_button.config(state=tk.NORMAL)
        self.reset_button.config(state=tk.DISABLED)
        self.update_loop()

    def pause_simulation(self):
        if not self.is_running:
            return
        
        self.is_running = False
        if self._after_id:
            self.after_cancel(self._after_id)
            self._after_id = None

        self.status_label.config(text="Pausado")
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
        self.reset_button.config(state=tk.NORMAL)

    def prepare_animation_data(self):
        """Calcula trayectorias para la población actual y las prepara para la animación."""
        if not self.ga.population:
            self.individuals_to_animate = []
            self.max_animation_frames = 0
            return
            
        fitness_scores = [self.ga._calculate_fitness(ind) for ind in self.ga.population]
        sorted_population = sorted(zip(self.ga.population, fitness_scores), key=lambda x: x[1], reverse=True)
        
        if not sorted_population:
             self.individuals_to_animate = []
             self.max_animation_frames = 0
             return

        best_fitness_score = sorted_population[0][1]
        best_individuals_set = {
            ind for ind, score in sorted_population 
            if abs(score - best_fitness_score) < 1e-9
        }

        self.individuals_to_animate = []
        for individual in self.ga.population:
            is_best = individual in best_individuals_set
            _, traj, crashed = self.simulator.calculate_trajectory(individual)
            self.individuals_to_animate.append({
                "trajectory": traj,
                "open_altitude": individual,
                "crashed": crashed,
                "is_best": is_best
            })
        
        all_x = [p[0] for data in self.individuals_to_animate for p in data['trajectory']]
        all_x.append(self.target_var.get())
        if all_x:
            self.min_x, self.max_x = min(all_x) - 100, max(all_x) + 100
        
        self.max_animation_frames = max((len(data['trajectory']) for data in self.individuals_to_animate), default=0)
        self._update_scaling_factors()

    def run_ga_and_update_info(self):
        """Ejecuta una generación del AG y actualiza las etiquetas de la UI."""
        best_individual, best_fitness, stop_reason, stagnation_count = self.ga.run_generation()
        landing_error, _, _ = self.simulator.calculate_trajectory(best_individual)
        
        self.generation_label.config(text=str(self.ga.generation))
        self.fitness_label.config(text=f"{best_fitness:.4f}")
        self.altitude_label.config(text=f"{best_individual:.2f}")
        self.error_label.config(text=f"{landing_error:.2f}")
        self.stagnation_label.config(text=f"{stagnation_count} gen.")
        return stop_reason

    def update_loop(self):
        if not self.is_running:
            return

        if self.animation_frame >= self.max_animation_frames:
            stop_reason = self.run_ga_and_update_info()

            if stop_reason:
                self.is_running = False # Detiene el bucle
                if stop_reason == "max_generations":
                    self.status_label.config(text=f"Máx. generaciones ({self.ga.generation})")
                elif stop_reason == "convergence":
                    self.status_label.config(text="Convergencia alcanzada")
                elif stop_reason == "stagnation":
                    self.status_label.config(text="Detenido por estancamiento")
                
                self.start_button.config(state=tk.DISABLED)
                self.stop_button.config(state=tk.DISABLED)
                self.reset_button.config(state=tk.NORMAL)
                self.after(20, self._draw_animation_frame) 
                return

            self.prepare_animation_data()
            self.animation_frame = 0 
            self.status_label.config(text=f"Simulando")
            
            base_pause_between_generations = 250
            pause = int(base_pause_between_generations / self.animation_speed_var.get())
            self._after_id = self.after(pause, self.update_loop)
        else:
            self._draw_animation_frame()
            self.animation_frame += self.animation_speed_var.get()
            self._after_id = self.after(20, self.update_loop)

    def _draw_background_and_target(self):
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 2 or h < 2: return False
        
        self.canvas.create_rectangle(0, 0, w, h * 0.9, fill="lightblue", outline="")
        self.canvas.create_rectangle(0, h * 0.9, w, h, fill="lightgreen", outline="")
        
        target_x, target_y = self._to_canvas_coords(self.target_var.get(), 0)
        self.canvas.create_rectangle(target_x - 10, target_y, target_x + 10, target_y + 10, fill="red", outline="black")
        self.canvas.create_text(target_x, target_y + 20, text="OBJETIVO", fill="black")
        return True

    def _draw_animation_frame(self):
        self.canvas.delete("all")
        if not self._draw_background_and_target(): return
        
        # Dibuja primero a los individuos "fantasma"
        for data in self.individuals_to_animate:
            if not data["is_best"]:
                self._draw_single_trajectory(data, is_best=False)
        
        # Dibuja a los mejores individuos encima, para que se vean claramente
        for data in self.individuals_to_animate:
            if data["is_best"]:
                self._draw_single_trajectory(data, is_best=True)

    def _draw_single_trajectory(self, data, is_best):
        traj = data['trajectory']
        current_frame_index = min(self.animation_frame, len(traj) - 1)
        if current_frame_index < 0: return

        path_to_draw = traj[0:current_frame_index + 1]
        canvas_path = [self._to_canvas_coords(p[0], p[1]) for p in path_to_draw]
        
        if len(canvas_path) > 1:
            if is_best:
                self.canvas.create_line(canvas_path, fill="#4a148c", width=3)
            else:
                self.canvas.create_line(canvas_path, fill="#a9a9a9", width=1, dash=(2, 4))
        
        if canvas_path:
            last_x, last_y = canvas_path[-1]
            sim_y = path_to_draw[-1][1]
            is_open = sim_y <= data['open_altitude']
            
            is_landed = current_frame_index == len(traj) - 1
            if is_landed and data["crashed"]:
                 self._draw_crash(last_x, last_y)
            else:
                self._draw_paratrooper(last_x, last_y, is_open, is_best)

    def _draw_static_scene(self):
        self.canvas.delete("all")
        
        _, test_traj, _ = self.simulator.calculate_trajectory(self.height_var.get() / 2)
        x_coords = [p[0] for p in test_traj]
        self.max_x = max(max(x_coords), self.target_var.get()) + 100 if x_coords else self.target_var.get() + 100
        self.min_x = min(min(x_coords), self.target_var.get()) - 100 if x_coords else self.target_var.get() - 100
        self._update_scaling_factors()

        self._draw_background_and_target()

if __name__ == "__main__":
    app = App()
    app.mainloop()
