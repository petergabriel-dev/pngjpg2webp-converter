"""One-window Tkinter UI for batch converting JPG/PNG images to WebP."""

from __future__ import annotations

import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, ttk
from typing import Iterable

from converter import ConversionResult, convert_images

FILE_TYPES = (("JPG and PNG images", "*.jpg *.jpeg *.png"), ("All files", "*.*"))


class WebPConverterApp:
    """Simple one-page converter UI."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("JPG/PNG to WebP Converter")
        self.root.resizable(False, False)

        self.selected_files: list[Path] = []
        self.output_folder: Path | None = None
        self.is_converting = False

        self.selected_count_var = tk.StringVar(value="Selected images: 0")
        self.output_folder_var = tk.StringVar(value="Output folder: not chosen")
        self.status_var = tk.StringVar(value="Select images and choose an output folder.")

        self._build_ui()
        self._update_convert_state()

    def _build_ui(self) -> None:
        main = ttk.Frame(self.root, padding=16)
        main.grid(row=0, column=0, sticky="nsew")

        title = ttk.Label(main, text="Batch convert JPG/PNG to WebP", font=("TkDefaultFont", 16, "bold"))
        title.grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        select_button = ttk.Button(main, text="Select Images", command=self.select_images)
        select_button.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=4)

        selected_label = ttk.Label(main, textvariable=self.selected_count_var)
        selected_label.grid(row=1, column=1, sticky="w", pady=4)

        folder_button = ttk.Button(main, text="Choose Output Folder", command=self.choose_output_folder)
        folder_button.grid(row=2, column=0, sticky="ew", padx=(0, 8), pady=4)

        folder_label = ttk.Label(main, textvariable=self.output_folder_var, width=48)
        folder_label.grid(row=2, column=1, sticky="w", pady=4)

        self.convert_button = ttk.Button(main, text="Convert to WebP", command=self.start_conversion)
        self.convert_button.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(12, 8))

        status_label = ttk.Label(main, textvariable=self.status_var, wraplength=520, justify="left")
        status_label.grid(row=4, column=0, columnspan=2, sticky="w", pady=(4, 0))

    def select_images(self) -> None:
        files = filedialog.askopenfilenames(
            title="Select JPG/PNG images",
            filetypes=FILE_TYPES,
        )
        self.selected_files = [Path(file_path) for file_path in files]
        self.selected_count_var.set(f"Selected images: {len(self.selected_files)}")
        self._set_status("Images selected." if self.selected_files else "No images selected.")
        self._update_convert_state()

    def choose_output_folder(self) -> None:
        folder = filedialog.askdirectory(title="Choose output folder")
        if folder:
            self.output_folder = Path(folder)
            self.output_folder_var.set(f"Output folder: {self.output_folder}")
            self._set_status("Output folder chosen.")
        self._update_convert_state()

    def start_conversion(self) -> None:
        if self.is_converting or not self.selected_files or self.output_folder is None:
            return

        self.is_converting = True
        self._update_convert_state()
        self._set_status("Starting conversion...")

        worker = threading.Thread(target=self._convert_worker, daemon=True)
        worker.start()

    def _convert_worker(self) -> None:
        results: list[ConversionResult] = []
        total = len(self.selected_files)

        for index, result in enumerate(convert_images(self.selected_files, self.output_folder), start=1):
            results.append(result)
            self.root.after(0, self._show_progress, index, total, result)

        self.root.after(0, self._finish_conversion, results)

    def _show_progress(self, index: int, total: int, result: ConversionResult) -> None:
        filename = result.source_path.name
        if result.success:
            self._set_status(f"Converted {index}/{total}: {filename}")
        else:
            self._set_status(f"Failed {index}/{total}: {filename} — {result.error}")

    def _finish_conversion(self, results: Iterable[ConversionResult]) -> None:
        result_list = list(results)
        converted = sum(1 for result in result_list if result.success)
        failed_results = [result for result in result_list if not result.success]

        if failed_results:
            failed_names = ", ".join(result.source_path.name for result in failed_results)
            self._set_status(f"Converted {converted} files. Failed {len(failed_results)}: {failed_names}")
        else:
            self._set_status(f"Converted {converted} files. Failed 0.")

        self.is_converting = False
        self._update_convert_state()

    def _set_status(self, message: str) -> None:
        self.status_var.set(message)

    def _update_convert_state(self) -> None:
        can_convert = bool(self.selected_files) and self.output_folder is not None and not self.is_converting
        self.convert_button.configure(state="normal" if can_convert else "disabled")


def _run_smoke_conversion(args: list[str]) -> int:
    if len(args) < 2:
        print("Usage: --smoke-convert OUTPUT_DIR INPUT [INPUT ...]", file=sys.stderr)
        return 2

    output_folder = Path(args[0])
    input_paths = [Path(arg) for arg in args[1:]]
    results = list(convert_images(input_paths, output_folder))
    for result in results:
        if result.success:
            print(f"converted {result.source_path} -> {result.output_path}")
        else:
            print(f"failed {result.source_path}: {result.error}", file=sys.stderr)
    return 0 if all(result.success for result in results) else 1


def main() -> None:
    if len(sys.argv) > 1 and sys.argv[1] == "--smoke-convert":
        raise SystemExit(_run_smoke_conversion(sys.argv[2:]))

    root = tk.Tk()
    WebPConverterApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
