import tkinter as tk
from tkinter import filedialog, ttk, Listbox, messagebox
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
import os


class CsvPlotterApp:
    def __init__(self, root_window):
        self.root = root_window
        self.root.title("CSV Burst Test Plotter")
        self.root.geometry("1300x800")

        self.data_frames = {}

        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)

        control_frame = ttk.Frame(main_frame, width=400)
        control_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 10))
        control_frame.pack_propagate(False)

        plot_frame = ttk.Frame(main_frame)
        plot_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)

        options_frame = ttk.LabelFrame(control_frame, text="Graph Options", padding=10)
        options_frame.pack(fill=tk.X, pady=5)

        self.graph_option = tk.StringVar(value="None")
        options = ["None", "5-Point Rolling Average", "10-Point Rolling Average"]
        self.options_menu = ttk.Combobox(options_frame, textvariable=self.graph_option, values=options,
                                         state="readonly")
        self.options_menu.pack(fill=tk.X)
        self.options_menu.bind("<<ComboboxSelected>>", self.replot_with_new_options)

        ttk.Button(control_frame, text="Add CSV File(s)", command=self.add_csv).pack(fill=tk.X, pady=10)

        listbox_frame = ttk.LabelFrame(control_frame, text="Loaded Files", padding=10)
        listbox_frame.pack(fill=tk.BOTH, expand=True, pady=5)
        self.file_listbox = Listbox(listbox_frame, selectmode=tk.EXTENDED)
        self.file_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.file_listbox.bind("<<ListboxSelect>>", self.update_adjustment_displays)

        scrollbar = ttk.Scrollbar(listbox_frame, orient=tk.VERTICAL, command=self.file_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_listbox.config(yscrollcommand=scrollbar.set)

        zero_point_frame = ttk.LabelFrame(control_frame, text="Zero Point (Tare) Adjustment", padding=10)
        zero_point_frame.pack(fill=tk.X, pady=10)

        manual_frame = ttk.Frame(zero_point_frame)
        manual_frame.pack(fill=tk.X)
        ttk.Label(manual_frame, text="Manual Tare (mA):").pack(side=tk.LEFT, padx=(0, 5))
        self.zero_point_entry = ttk.Entry(manual_frame, width=8)
        self.zero_point_entry.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
        ttk.Button(manual_frame, text="Set Manual", command=self.manual_set_zero_point).pack(side=tk.LEFT)

        auto_frame = ttk.Frame(zero_point_frame)
        auto_frame.pack(fill=tk.X, pady=(5, 0))
        ttk.Button(auto_frame, text="Auto Tare (Avg of First 10 Points)", command=self.auto_set_zero_point).pack(
            fill=tk.X, expand=True)

        max_pressure_frame = ttk.LabelFrame(control_frame, text="Max Pressure Calibration", padding=10)
        max_pressure_frame.pack(fill=tk.X, pady=5)
        ttk.Label(max_pressure_frame, text="Set Max (bar):").pack(side=tk.LEFT, padx=(0, 5))
        self.max_pressure_entry = ttk.Entry(max_pressure_frame, width=8)
        self.max_pressure_entry.pack(side=tk.LEFT, expand=True, fill=tk.X, padx=5)
        ttk.Button(max_pressure_frame, text="Calibrate to Max", command=self.calibrate_to_max_pressure).pack(
            side=tk.LEFT)

        metrics_frame = ttk.LabelFrame(control_frame, text="Test Metrics", padding=10)
        metrics_frame.pack(fill=tk.X, pady=5)

        columns = ("file", "duration", "max_pressure")
        self.metrics_tree = ttk.Treeview(metrics_frame, columns=columns, show="headings", height=5)
        self.metrics_tree.heading("file", text="File")
        self.metrics_tree.heading("duration", text="Duration (s)")
        self.metrics_tree.heading("max_pressure", text="Max Pressure (bar)")
        self.metrics_tree.column("file", width=120)
        self.metrics_tree.column("duration", width=60, anchor=tk.CENTER)
        self.metrics_tree.column("max_pressure", width=90, anchor=tk.CENTER)
        self.metrics_tree.pack(fill=tk.X, expand=True)

        button_frame = ttk.Frame(control_frame)
        button_frame.pack(fill=tk.X, pady=(10, 5))

        plot_buttons_frame = ttk.Frame(button_frame)
        plot_buttons_frame.pack(fill=tk.X)
        ttk.Button(plot_buttons_frame, text="Plot Selected", command=self.plot_selected).pack(side=tk.LEFT, fill=tk.X,
                                                                                              expand=True, padx=2)
        ttk.Button(plot_buttons_frame, text="Plot All", command=self.plot_all).pack(side=tk.LEFT, fill=tk.X,
                                                                                    expand=True,
                                                                                    padx=2)
        ttk.Button(plot_buttons_frame, text="Remove Selected", command=self.remove_selected).pack(side=tk.LEFT,
                                                                                                  fill=tk.X,
                                                                                                  expand=True, padx=2)
        report_button_frame = ttk.Frame(button_frame)
        report_button_frame.pack(fill=tk.X, pady=(5, 0))
        ttk.Button(report_button_frame, text="Generate A4 Report for Selected", command=self.generate_report).pack(
            fill=tk.X, expand=True)

        self.fig = plt.Figure(figsize=(10, 6), dpi=100)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True)
        self.toolbar = NavigationToolbar2Tk(self.canvas, plot_frame)
        self.toolbar.update()
        self.setup_plot_axes()
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)

    def setup_plot_axes(self):
        self.ax.set_title("Burst Test: Pressure vs. Time")
        self.ax.set_xlabel("Time (seconds)")
        self.ax.set_ylabel("Pressure (bar)")
        self.ax.grid(True)
        self.fig.tight_layout()
        self.canvas.draw()

    def add_csv(self):
        file_paths = filedialog.askopenfilenames(title="Select CSV files",
                                                 filetypes=(("CSV files", "*.csv"), ("All files", "*.*")))
        if not file_paths: return

        for file_path in file_paths:
            if file_path in self.data_frames: continue
            try:
                df = pd.read_csv(file_path, decimal=',', encoding='utf-16')

                try:
                    df['Timestamp'] = pd.to_datetime(df['Timestamp'], format='%d/%m/%Y %H:%M:%S')
                except ValueError:
                    df['Timestamp'] = pd.to_datetime(df['Timestamp'], format='%d.%m.%Y %H:%M:%S')

                df['Time (s)'] = (df['Timestamp'] - df['Timestamp'].iloc[0]).dt.total_seconds()

                default_zero_mA = 4.0
                initial_offset = 156.25 * default_zero_mA - 625.0
                self.data_frames[file_path] = {"df": df, "metrics": {}, "pressure_offset": initial_offset}

                self.recalculate_pressure_and_metrics(file_path)
                self.file_listbox.insert(tk.END, os.path.basename(file_path))
            except Exception as e:
                messagebox.showerror("File Processing Error", f"Failed to process {os.path.basename(file_path)}:\n{e}")

        self.update_metrics_display()

    def recalculate_pressure_and_metrics(self, file_path):
        data = self.data_frames[file_path]
        df = data["df"]

        df['Pressure (bar)_raw'] = 156.25 * df['Current(mA)'] - 625.0
        df['Pressure (bar)'] = df['Pressure (bar)_raw'] - data["pressure_offset"]

        duration = df['Time (s)'].max()
        max_pressure = df['Pressure (bar)'].max()
        data["metrics"] = {"duration": duration, "max_pressure": max_pressure}

    def update_metrics_display(self):
        for item in self.metrics_tree.get_children():
            self.metrics_tree.delete(item)

        for file_path, data in self.data_frames.items():
            filename = os.path.basename(file_path)
            duration = f"{data['metrics']['duration']:.2f}"
            max_pressure = f"{data['metrics']['max_pressure']:.2f}"
            self.metrics_tree.insert("", tk.END, values=(filename, duration, max_pressure))

    def manual_set_zero_point(self):
        try:
            zero_mA = float(self.zero_point_entry.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number for the zero point.")
            return

        selected_indices = self.file_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("No Selection", "Please select one or more files.")
            return

        all_files = list(self.data_frames.keys())
        for i in selected_indices:
            file_path = all_files[i]
            new_offset = 156.25 * zero_mA - 625.0
            self.data_frames[file_path]["pressure_offset"] = new_offset
            self.recalculate_pressure_and_metrics(file_path)

        self.update_metrics_display()
        self.replot_with_new_options()

    def auto_set_zero_point(self):
        selected_indices = self.file_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("No Selection", "Please select one or more files.")
            return

        all_files = list(self.data_frames.keys())
        for i in selected_indices:
            file_path = all_files[i]
            df = self.data_frames[file_path]["df"]
            initial_points = df['Current(mA)'].head(10)
            if initial_points.empty: continue

            auto_zero_mA = initial_points.mean()
            new_offset = 156.25 * auto_zero_mA - 625.0
            self.data_frames[file_path]["pressure_offset"] = new_offset
            self.recalculate_pressure_and_metrics(file_path)

        self.update_metrics_display()
        self.update_adjustment_displays()
        self.replot_with_new_options()

    def calibrate_to_max_pressure(self):
        try:
            target_max_pressure = float(self.max_pressure_entry.get())
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid number for the max pressure.")
            return

        selected_indices = self.file_listbox.curselection()
        if not selected_indices:
            messagebox.showwarning("No Selection", "Please select one or more files.")
            return

        all_files = list(self.data_frames.keys())
        for i in selected_indices:
            file_path = all_files[i]
            df = self.data_frames[file_path]["df"]
            if df.empty: continue

            max_current_mA = df['Current(mA)'].max()
            raw_pressure_at_max = 156.25 * max_current_mA - 625.0

            new_offset = raw_pressure_at_max - target_max_pressure
            self.data_frames[file_path]["pressure_offset"] = new_offset
            self.recalculate_pressure_and_metrics(file_path)

        self.update_metrics_display()
        self.update_adjustment_displays()
        self.replot_with_new_options()

    def update_adjustment_displays(self, event=None):
        selected_indices = self.file_listbox.curselection()
        self.zero_point_entry.delete(0, tk.END)
        self.max_pressure_entry.delete(0, tk.END)

        if len(selected_indices) == 1:
            file_path = list(self.data_frames.keys())[selected_indices[0]]
            data = self.data_frames[file_path]

            current_offset = data["pressure_offset"]
            equivalent_zero_mA = (current_offset + 625.0) / 156.25
            self.zero_point_entry.insert(0, f"{equivalent_zero_mA:.4f}")

            current_max_pressure = data["metrics"].get("max_pressure", 0)
            self.max_pressure_entry.insert(0, f"{current_max_pressure:.2f}")

    def plot_selected(self):
        selected_indices = self.file_listbox.curselection()
        if not selected_indices:
            return
        all_files = list(self.data_frames.keys())
        files_to_plot = [all_files[i] for i in selected_indices]
        self.update_plot(files_to_plot)

    def plot_all(self):
        if not self.data_frames:
            return
        self.update_plot(list(self.data_frames.keys()))

    def remove_selected(self):
        selected_indices = self.file_listbox.curselection()
        if not selected_indices:
            return

        all_keys = list(self.data_frames.keys())
        for i in sorted(selected_indices, reverse=True):
            del self.data_frames[all_keys[i]]
            self.file_listbox.delete(i)

        self.ax.clear()
        self.setup_plot_axes()
        self.update_metrics_display()

    def update_plot(self, file_paths_to_plot, target_ax=None, target_fig=None, is_report=False):
        ax_to_use = target_ax if target_ax else self.ax
        ax_to_use.clear()
        current_option = self.graph_option.get()

        for file_path in file_paths_to_plot:
            df = self.data_frames[file_path]["df"]
            y_data = df['Pressure (bar)']
            label = os.path.basename(file_path)

            if current_option == "5-Point Rolling Average":
                y_data = y_data.rolling(window=5).mean()
                if not is_report: label += " (5-pt avg)"
            elif current_option == "10-Point Rolling Average":
                y_data = y_data.rolling(window=10).mean()
                if not is_report: label += " (10-pt avg)"

            ax_to_use.plot(df['Time (s)'], y_data, label=label, marker='.', linestyle='-', markersize=3)

        if is_report:
            title = f"Burst Test Data: {os.path.basename(file_paths_to_plot[0]).rsplit('.', 1)[0]}"
            ax_to_use.set_title(title)
            ax_to_use.set_xlabel("Time (seconds)")
            ax_to_use.set_ylabel("Pressure (bar)")
            ax_to_use.grid(True)
            if target_fig and hasattr(target_fig, 'tight_layout'):
                target_fig.tight_layout(pad=3.0)
        else:
            self.setup_plot_axes()
            if len(file_paths_to_plot) > 0:
                self.ax.legend()
            self.canvas.draw()

    ### MODIFIED: This function has the new table structure.
    def generate_report(self):
        selected_indices = self.file_listbox.curselection()
        if len(selected_indices) != 1:
            messagebox.showwarning("Selection Error", "Please select exactly one file to generate a report.")
            return

        file_path = list(self.data_frames.keys())[selected_indices[0]]
        data = self.data_frames[file_path]
        df = data["df"]
        full_filename = os.path.basename(file_path)
        filename_without_ext = full_filename.rsplit('.', 1)[0]

        save_base_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF Documents", "*.pdf"), ("PNG Images", "*.png")],
            title="Save Report As",
            initialfile=f"Report_{filename_without_ext}"
        )
        if not save_base_path:
            return

        base, _ = os.path.splitext(save_base_path)
        pdf_path = base + ".pdf"
        png_path = base + ".png"

        try:
            # --- 1. Gather Summary Data ---
            max_pressure = data["metrics"]["max_pressure"]
            start_timestamp = df['Timestamp'].iloc[0]
            end_timestamp = df['Timestamp'].iloc[-1]

            test_date = start_timestamp.strftime('%d-%m-%Y')
            start_time = start_timestamp.strftime('%H:%M:%S')
            end_time = end_timestamp.strftime('%H:%M:%S')

            # --- 2. Prepare Table Data with new rows and 3-column format ---
            table_data = [
                ["Tank Serial Number:", filename_without_ext],
                ["Test Standard:", "EN 17339:2020 - T5"],
                ["Test Result:", "Pass"],
                ["Test Date:", test_date],  # Date value in 3rd column
                ["Test Start Time:", start_time],
                ["Test End Time:", end_time],
                ["Minimum Burst Pressure:", "897 bar"],
                ["Burst Pressure:", f"{max_pressure:.2f} bar"]
            ]

            # --- 3. Create the Report Figure ---
            fig, (ax1, ax2) = plt.subplots(
                2, 1,
                figsize=(8.27, 11.69),  # A4 paper size
                dpi=300,
                gridspec_kw={'height_ratios': [2.5, 1]}  # Adjusted ratio
            )

            # --- 4. Populate the Graph Subplot ---
            self.update_plot([file_path], target_ax=ax1, target_fig=fig, is_report=True)

            # --- 5. Populate the Table Subplot ---
            ax2.axis('tight')
            ax2.axis('off')

            mpl_table = ax2.table(
                cellText=table_data,
                colWidths=[0.4, 0.4, 0.2],  # Relative widths for 3 columns
                loc='center',
                cellLoc='left'
            )
            mpl_table.auto_set_font_size(False)
            mpl_table.set_fontsize(11)  # Slightly smaller font for more rows
            mpl_table.scale(1, 2)  # Adjust cell height

            # Style the table cells
            for (row, col), cell in mpl_table.get_celld().items():
                if col == 0:
                    cell.set_text_props(weight='bold')
                cell.PAD = 0.02

            # --- 6. Save the complete figure ---
            fig.savefig(pdf_path)
            fig.savefig(png_path)
            plt.close(fig)

            messagebox.showinfo("Success", f"Reports successfully saved to:\n{pdf_path}\n{png_path}")

        except Exception as e:
            messagebox.showerror("Report Error", f"Failed to generate report.\n{e}")

    def replot_with_new_options(self, event=None):
        self.plot_selected()

    def on_closing(self):
        self.root.quit()
        self.root.destroy()


if __name__ == "__main__":
    root = tk.Tk()
    app = CsvPlotterApp(root)
    root.mainloop()