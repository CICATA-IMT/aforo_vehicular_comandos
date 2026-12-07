"""Interfaz grafica para realizar el aforo vehicular manual."""

from pathlib import Path
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any

import cv2
from PIL import Image, ImageTk

from aforo.counter import CATEGORIES, VehicleCounter
from aforo.persistence import save_results
from aforo.video_stream import VideoEvent, VideoStream


VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".wmv", ".m4v"}
PLAYBACK_SPEEDS = {"1x": 1.0, "1.5x": 1.5, "2x": 2.0, "3x": 3.0}
KEY_CATEGORIES = {
    "q": "Motos",
    "w": "Carros",
    "e": "Camionetas",
    "f": "Autobuses",
    #"r": "Trailers",
}


class AforoApp:
    def __init__(self, root: tk.Tk, video_directory: Path) -> None:
        self.root = root
        self.video_directory = video_directory
        self.video_paths = self._find_videos()
        self.counters: dict[str, VehicleCounter] = {}
        self.lines: dict[str, tuple[float, float, float, float]] = {}
        self.current_video: Path | None = None
        self.stream: VideoStream | None = None
        self.video_fps = 25.0
        self.playback_speed = 1.0
        self.playback_speed_var = tk.StringVar(value="1x")
        self.video_size: tuple[int, int] | None = None
        self.photo: ImageTk.PhotoImage | None = None
        self.last_frame: Any | None = None
        self.frame_size: tuple[int, int] | None = None
        self.drawing_line = False
        self.line_start: tuple[float, float] | None = None
        self.line_item: int | None = None
        self.after_id: str | None = None
        self.paused = False
        self.finished = False

        self._build_interface()
        self.root.bind_all("<KeyPress>", self._on_key_press)
        self.root.protocol("WM_DELETE_WINDOW", self._close)
        self._populate_video_list()

    def _find_videos(self) -> list[Path]:
        try:
            return sorted(
                (
                    path
                    for path in self.video_directory.iterdir()
                    if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS
                ),
                key=lambda path: path.name.lower(),
            )
        except OSError as error:
            messagebox.showerror(
                "Error al buscar videos",
                f"No se pudo leer la carpeta de videos:\n{error}",
                parent=self.root,
            )
            return []

    def _build_interface(self) -> None:
        self.root.title("Sistema de aforo vehicular manual")
        self.root.geometry("1120x760")
        self.root.minsize(850, 580)

        container = ttk.Frame(self.root, padding=12)
        container.pack(fill=tk.BOTH, expand=True)
        container.columnconfigure(0, weight=1)
        container.rowconfigure(1, weight=1)

        ttk.Label(
            container,
            text="Aforo vehicular manual",
            font=("Segoe UI", 18, "bold"),
        ).grid(row=0, column=0, sticky="w", pady=(0, 10))

        content = ttk.Frame(container)
        content.grid(row=1, column=0, sticky="nsew")
        content.columnconfigure(0, weight=1)
        content.rowconfigure(0, weight=1)

        self.video_canvas = tk.Canvas(
            content,
            background="#101820",
            highlightthickness=0,
            width=720,
            height=480,
        )
        self.video_canvas.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.placeholder_item = self.video_canvas.create_text(
            360,
            240,
            text="Selecciona un video para comenzar",
            fill="#d7e1ea",
            font=("Segoe UI", 14),
        )
        self.frame_item: int | None = None
        self.video_canvas.bind("<Configure>", self._on_canvas_resize)
        self.video_canvas.bind("<ButtonPress-1>", self._on_line_start)
        self.video_canvas.bind("<B1-Motion>", self._on_line_drag)
        self.video_canvas.bind("<ButtonRelease-1>", self._on_line_end)

        sidebar = ttk.Frame(content, width=260)
        sidebar.grid(row=0, column=1, sticky="ns")
        sidebar.grid_propagate(False)
        ttk.Label(sidebar, text="Videos disponibles", font=("Segoe UI", 11, "bold")).pack(
            anchor="w", pady=(0, 6)
        )
        list_frame = ttk.Frame(sidebar)
        list_frame.pack(fill=tk.BOTH, expand=True)
        self.video_list = tk.Listbox(
            list_frame,
            exportselection=False,
            activestyle="dotbox",
            font=("Segoe UI", 10),
        )
        self.video_list.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar = ttk.Scrollbar(
            list_frame, orient=tk.VERTICAL, command=self.video_list.yview
        )
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.video_list.configure(yscrollcommand=scrollbar.set)
        self.video_list.bind("<<ListboxSelect>>", self._on_video_selected)

        controls = ttk.Frame(sidebar)
        controls.pack(fill=tk.X, pady=(10, 0))
        speed_controls = ttk.LabelFrame(controls, text="Velocidad del video")
        speed_controls.pack(fill=tk.X, pady=(0, 6))
        for label, speed in PLAYBACK_SPEEDS.items():
            ttk.Radiobutton(
                speed_controls,
                text=label,
                value=label,
                variable=self.playback_speed_var,
                style="Toolbutton",
                command=lambda selected_speed=speed: self._set_playback_speed(
                    selected_speed
                ),
            ).pack(side=tk.LEFT, expand=True, fill=tk.X)
        self.play_button = ttk.Button(
            controls, text="Pausar", command=self._toggle_playback
        )
        self.play_button.pack(fill=tk.X, pady=(0, 6))
        self.line_button = ttk.Button(
            controls, text="Dibujar linea de referencia", command=self._toggle_line_mode
        )
        self.line_button.pack(fill=tk.X)
        self.save_button = ttk.Button(
            controls,
            text="Guardar aforo actual",
            command=self._save_current_results,
            state=tk.DISABLED,
        )
        self.save_button.pack(fill=tk.X, pady=(6, 6))
        self.reset_button = ttk.Button(
            controls,
            text="Reiniciar video y conteos",
            command=self._reset_video_and_counts,
            state=tk.DISABLED,
        )
        self.reset_button.pack(fill=tk.X)
        for widget in (
            self.video_list,
            self.play_button,
            self.line_button,
            self.save_button,
            self.reset_button,
        ):
            widget.bind("<KeyPress-space>", self._on_key_press, add="+")

        self.state_label = ttk.Label(
            container, text="Video no seleccionado", font=("Segoe UI", 10, "bold")
        )
        self.state_label.grid(row=2, column=0, sticky="w", pady=(10, 4))

        self.count_label = ttk.Label(
            container, text=self._format_counts(None), font=("Segoe UI", 10)
        )
        self.count_label.grid(row=3, column=0, sticky="w", pady=(0, 8))

        ttk.Label(
            container,
            text="Teclas de aforo: Q = Motos   W = Carros   E = Camionetas   "
            "F = Autobuses  Barra espaciadora = Pausar / reanudar",
            font=("Segoe UI", 9),
        ).grid(row=4, column=0, sticky="w")

    def _populate_video_list(self) -> None:
        for path in self.video_paths:
            self.video_list.insert(tk.END, path.name)
        if not self.video_paths:
            self.video_list.insert(tk.END, "No se encontraron videos")
            self.video_list.configure(state=tk.DISABLED)

    def _on_video_selected(self, _event: tk.Event) -> None:
        selection = self.video_list.curselection()
        if not selection or selection[0] >= len(self.video_paths):
            return
        self._start_video(self.video_paths[selection[0]])

    def _start_video(self, video_path: Path) -> None:
        self._stop_stream()
        self.current_video = video_path
        self.root.title(f"Sistema de aforo vehicular manual - {video_path.name}")
        self.counters.setdefault(video_path.name, VehicleCounter())
        self.video_size = None
        self.last_frame = None
        self.frame_size = None
        self.finished = False
        self.paused = False
        self.drawing_line = False
        self.line_start = None
        self.line_button.configure(text="Dibujar linea de referencia")
        self.play_button.configure(text="Pausar")
        self.save_button.configure(state=tk.NORMAL)
        self.reset_button.configure(state=tk.NORMAL)
        self._clear_frame()
        self._update_counts()
        self._set_state("Analizando video")

        self.stream = VideoStream(video_path)
        self.stream.start()
        self._schedule_poll(0)

    def _stop_stream(self) -> None:
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        if self.stream is not None:
            self.stream.stop()
            self.stream = None

    def _schedule_poll(self, delay_ms: int) -> None:
        if self.stream is not None and not self.paused:
            self.after_id = self.root.after(delay_ms, self._poll_stream)

    def _poll_stream(self) -> None:
        self.after_id = None
        stream = self.stream
        if stream is None or self.paused:
            return

        event = stream.get_event()
        if event is None:
            self._schedule_poll(8)
            return
        self._handle_video_event(event)

    def _handle_video_event(self, event: VideoEvent) -> None:
        if event.kind == "ready":
            self.video_fps = event.fps or 25.0
            self._schedule_poll(0)
        elif event.kind == "frame" and event.frame is not None:
            height, width = event.frame.shape[:2]
            self.video_size = (width, height)
            self._render_frame(event.frame)
            self._schedule_poll(self._frame_delay_ms())
        elif event.kind == "end":
            self._finish_video()
        elif event.kind == "error":
            self._stop_stream()
            self.play_button.configure(text="Reproducir")
            self._set_state("Error al reproducir video")
            messagebox.showerror(
                "Error de reproduccion",
                event.error or "Ocurrio un error al leer el video.",
                parent=self.root,
            )

    def _render_frame(self, frame: Any) -> None:
        canvas_width = self.video_canvas.winfo_width()
        canvas_height = self.video_canvas.winfo_height()
        if canvas_width <= 1 or canvas_height <= 1:
            self._schedule_poll(8)
            return

        frame_height, frame_width = frame.shape[:2]
        self.last_frame = frame
        scale = min(canvas_width / frame_width, canvas_height / frame_height)
        display_width = max(1, round(frame_width * scale))
        display_height = max(1, round(frame_height * scale))
        resized = cv2.resize(frame, (display_width, display_height))
        rgb_frame = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        self.photo = ImageTk.PhotoImage(Image.fromarray(rgb_frame))
        center_x = canvas_width // 2
        center_y = canvas_height // 2

        if self.frame_item is None:
            self.frame_item = self.video_canvas.create_image(
                center_x, center_y, image=self.photo, anchor=tk.CENTER, tags="frame"
            )
        else:
            self.video_canvas.coords(self.frame_item, center_x, center_y)
            self.video_canvas.itemconfigure(self.frame_item, image=self.photo)
        self.video_canvas.itemconfigure(self.placeholder_item, state=tk.HIDDEN)
        self.frame_size = (display_width, display_height)
        self._draw_reference_line()

    def _on_canvas_resize(self, _event: tk.Event) -> None:
        if self.last_frame is not None:
            self._render_frame(self.last_frame)
        elif self.frame_item is None:
            self.video_canvas.coords(
                self.placeholder_item,
                self.video_canvas.winfo_width() // 2,
                self.video_canvas.winfo_height() // 2,
            )

    def _draw_reference_line(self) -> None:
        if (
            self.current_video is None
            or self.frame_size is None
            or self.video_size is None
        ):
            return
        line = self.lines.get(self.current_video.name)
        if line is None:
            if self.line_item is not None:
                self.video_canvas.delete(self.line_item)
                self.line_item = None
            return

        canvas_width = self.video_canvas.winfo_width()
        canvas_height = self.video_canvas.winfo_height()
        display_width, display_height = self.frame_size
        offset_x = (canvas_width - display_width) / 2
        offset_y = (canvas_height - display_height) / 2
        x1 = offset_x + line[0] * display_width
        y1 = offset_y + line[1] * display_height
        x2 = offset_x + line[2] * display_width
        y2 = offset_y + line[3] * display_height
        if self.line_item is None:
            self.line_item = self.video_canvas.create_line(
                x1, y1, x2, y2, fill="#ff3b30", width=3, tags="reference-line"
            )
        else:
            self.video_canvas.coords(self.line_item, x1, y1, x2, y2)
        self.video_canvas.tag_raise(self.line_item)

    def _on_line_start(self, event: tk.Event) -> None:
        if not self.drawing_line or self.video_size is None:
            return
        point = self._normalized_point(event.x, event.y)
        if point is None:
            return
        self.line_start = point
        self.lines.pop(self.current_video.name, None)

    def _on_line_drag(self, event: tk.Event) -> None:
        if not self.drawing_line or self.line_start is None:
            return
        point = self._normalized_point(event.x, event.y)
        if point is None:
            return
        self.lines[self.current_video.name] = (
            self.line_start[0],
            self.line_start[1],
            point[0],
            point[1],
        )
        self._draw_reference_line()

    def _on_line_end(self, event: tk.Event) -> None:
        if not self.drawing_line or self.line_start is None:
            return
        point = self._normalized_point(event.x, event.y)
        if point is not None:
            self.lines[self.current_video.name] = (
                self.line_start[0],
                self.line_start[1],
                point[0],
                point[1],
            )
            self._draw_reference_line()
        self.line_start = None
        self.drawing_line = False
        self.line_button.configure(text="Dibujar linea de referencia")

    def _normalized_point(self, x: int, y: int) -> tuple[float, float] | None:
        if self.video_size is None or self.frame_size is None:
            return None
        canvas_width = self.video_canvas.winfo_width()
        canvas_height = self.video_canvas.winfo_height()
        display_width, display_height = self.frame_size
        offset_x = (canvas_width - display_width) / 2
        offset_y = (canvas_height - display_height) / 2
        image_x = x - offset_x
        image_y = y - offset_y
        if not (0 <= image_x <= display_width and 0 <= image_y <= display_height):
            return None
        return image_x / display_width, image_y / display_height

    def _toggle_line_mode(self) -> None:
        if self.current_video is None or self.video_size is None or self.finished:
            return
        self.drawing_line = not self.drawing_line
        self.line_start = None
        self.line_button.configure(
            text="Arrastra una linea..." if self.drawing_line
            else "Dibujar linea de referencia"
        )

    def _toggle_playback(self) -> None:
        if self.current_video is None:
            self._set_state("Video no seleccionado")
            return
        if self.finished:
            self._start_video(self.current_video)
            return
        if self.paused:
            self.paused = False
            self.play_button.configure(text="Pausar")
            self._set_state("Analizando video")
            self._schedule_poll(0)
        else:
            self.paused = True
            if self.after_id is not None:
                self.root.after_cancel(self.after_id)
                self.after_id = None
            self.play_button.configure(text="Reanudar")
            self._set_state("Video pausado")

    def _set_playback_speed(self, speed: float) -> None:
        self.playback_speed = speed

    def _frame_delay_ms(self) -> int:
        return max(1, round(1000 / (self.video_fps * self.playback_speed)))

    def _on_key_press(self, event: tk.Event) -> str | None:
        key = event.char.lower()
        if key in KEY_CATEGORIES:
            self._increment_count(KEY_CATEGORIES[key])
            return "break"
        if event.keysym == "space":
            self._toggle_playback()
            return "break"
        return None

    def _increment_count(self, category: str) -> None:
        if self.current_video is None or self.finished:
            return
        self.counters[self.current_video.name].increment(category)
        self._update_counts()

    def _update_counts(self) -> None:
        self.count_label.configure(text=self._format_counts(self.current_video))

    def _format_counts(self, video_path: Path | None) -> str:
        counter = self.counters.get(video_path.name) if video_path is not None else None
        counts = counter.counts if counter is not None else {name: 0 for name in CATEGORIES}
        total = counter.total if counter is not None else 0
        return (
            f"Motos: {counts['Motos']}   |   Carros: {counts['Carros']}   |   "
            f"Camionetas: {counts['Camionetas']}   |   Autobuses: "
            f"{counts['Autobuses']}   | " #  Trailers: {counts['Trailers']}   |   "
            f"Aforo total: {total}"
        )

    def _finish_video(self) -> None:
        if self.current_video is None or self.finished:
            return
        self.finished = True
        self.paused = False
        self._stop_stream()
        self.play_button.configure(text="Reproducir")
        self._set_state("Video finalizado")
        self._save_current_results(show_confirmation=False)

    def _save_current_results(self, show_confirmation: bool = True) -> bool:
        if self.current_video is None:
            self._set_state("Video no seleccionado")
            return False
        try:
            output_path = save_results(
                self.current_video, self.counters[self.current_video.name].counts
            )
        except OSError as error:
            messagebox.showerror(
                "Error al guardar",
                f"No se pudieron guardar los resultados:\n{error}",
                parent=self.root,
            )
            return False
        if show_confirmation:
            messagebox.showinfo(
                "Aforo guardado",
                f"El conteo actual se guardo en:\n{output_path}",
                parent=self.root,
            )
        else:
            self.root.title(f"Aforo vehicular manual - Guardado: {output_path.name}")
        return True

    def _reset_video_and_counts(self) -> None:
        if self.current_video is None:
            self._set_state("Video no seleccionado")
            return
        video_path = self.current_video
        self.counters[video_path.name] = VehicleCounter()
        self._start_video(video_path)

    def _set_state(self, state: str) -> None:
        self.state_label.configure(text=state)

    def _clear_frame(self) -> None:
        if self.frame_item is not None:
            self.video_canvas.delete(self.frame_item)
            self.frame_item = None
        if self.line_item is not None:
            self.video_canvas.delete(self.line_item)
            self.line_item = None
        self.photo = None
        self.last_frame = None
        self.video_canvas.itemconfigure(self.placeholder_item, state=tk.NORMAL)
        self.video_canvas.coords(
            self.placeholder_item,
            self.video_canvas.winfo_width() // 2,
            self.video_canvas.winfo_height() // 2,
        )

    def _close(self) -> None:
        self._stop_stream()
        self.root.destroy()
