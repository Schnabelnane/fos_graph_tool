# gui/mpl_view.py

def launch_mpl_window(
        curves,
        title="FOS Plot",
        xlabel="Position [mm]",
        ylabel="Dehnung [μm/m]",
        xlim=None,
        ylim=None
):
    """
    Startet interaktives Matplotlib-Fenster mit Kurvenbearbeitung.
    Lazy import: Matplotlib wird erst beim Aufruf geladen.
    """
    import matplotlib
    matplotlib.use('TkAgg')
    import matplotlib.pyplot as plt
    import tkinter as tk
    from tkinter import colorchooser, filedialog
    from matplotlib.widgets import Button, CheckButtons, RadioButtons
    from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

    # 1) Tkinter-Hauptfenster
    root = tk.Tk()
    root.wm_title(title)

    # 2) Figure & Axes
    fig = plt.Figure(figsize=(8, 5))
    ax = fig.add_subplot(111)
    ax.set_title(title, fontsize=14, fontweight='bold')
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    if xlim:
        ax.set_xlim(xlim)
    if ylim:
        ax.set_ylim(ylim)
    ax.grid(True, alpha=0.3)
    fig.subplots_adjust(right=0.75)

    # 3) Plot-Linien anlegen
    lines = {}
    for c in curves:
        ln, = ax.plot(
            c['x'], c['y'], label=c['label'],
            linewidth=2.0, linestyle='-', marker=None
        )
        lines[c['label']] = ln

    # 4) Legende
    legend = ax.legend(loc='upper left', fontsize=9)

    # 5) Canvas/Toolbar
    canvas = FigureCanvasTkAgg(fig, master=root)
    canvas.draw()
    canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)
    toolbar = NavigationToolbar2Tk(canvas, root)
    toolbar.update()

    # 6) Controls-Area
    labels = list(lines.keys())

    # 6a) CheckButtons
    cb_ax = fig.add_axes([0.78, 0.55, 0.2, 0.35], frameon=False)
    cb = CheckButtons(cb_ax, labels, [True] * len(labels))

    def on_check(label):
        ln = lines[label]
        ln.set_visible(not ln.get_visible())
        canvas.draw_idle()

    cb.on_clicked(on_check)

    # 6b) RadioButtons
    rb_ax = fig.add_axes([0.78, 0.45, 0.2, 0.08], frameon=False)
    radio = RadioButtons(rb_ax, labels, active=0)
    selected = {'label': labels[0]}

    def on_select(label):
        selected['label'] = label

    radio.on_clicked(on_select)

    # 7) Farb-Button
    color_ax = fig.add_axes([0.78, 0.38, 0.2, 0.05])
    color_btn = Button(color_ax, 'Farbe')

    def on_color(event):
        lbl = selected['label']
        clr = colorchooser.askcolor(title=f"Farbe für {lbl}")[1]
        if clr:
            ln = lines[lbl]
            ln.set_color(clr)
            for leg_line, leg_text in zip(legend.get_lines(), legend.get_texts()):
                if leg_text.get_text() == lbl:
                    leg_line.set_color(clr)
            canvas.draw_idle()

    color_btn.on_clicked(on_color)

    # 8) Linienstil-Button
    style_ax = fig.add_axes([0.78, 0.31, 0.2, 0.05])
    style_btn = Button(style_ax, 'Linienstil')
    styles = ['-', '--', ':', '-.']
    style_index = {'idx': 0}

    def on_style(event):
        lbl = selected['label']
        style_index['idx'] = (style_index['idx'] + 1) % len(styles)
        lines[lbl].set_linestyle(styles[style_index['idx']])
        canvas.draw_idle()

    style_btn.on_clicked(on_style)

    # 9) Marker-Dialog-Button
    marker_ax = fig.add_axes([0.78, 0.24, 0.2, 0.05])
    marker_btn = Button(marker_ax, 'Marker...')

    def on_marker(event):
        lbl = selected['label']
        ln = lines[lbl]
        dialog = tk.Toplevel(root)
        dialog.wm_title(f"Marker für {lbl}")

        tk.Label(dialog, text="Marker-Typ:").grid(row=0, column=0)
        types = ['None', 'o', 's', '^', 'd', 'x', '+', '*']
        mtype_var = tk.StringVar(value=ln.get_marker() or 'None')
        tk.OptionMenu(dialog, mtype_var, *types).grid(row=0, column=1)

        tk.Label(dialog, text="Intervall (jeder x-te):").grid(row=1, column=0)
        interval_var = tk.IntVar(value=1)
        tk.Spinbox(dialog, from_=1, to=100, textvariable=interval_var, width=5).grid(row=1, column=1)

        def apply_marker():
            mt = mtype_var.get()
            inter = interval_var.get()
            if mt == 'None':
                ln.set_marker(None)
                ln.set_markevery(None)
            else:
                ln.set_marker(mt)
                ln.set_markevery(inter)
            canvas.draw_idle()
            dialog.destroy()

        tk.Button(dialog, text="OK", command=apply_marker).grid(row=2, column=0, columnspan=2)

    marker_btn.on_clicked(on_marker)

    # 10) Export-Button
    export_ax = fig.add_axes([0.78, 0.17, 0.2, 0.05])
    export_btn = Button(export_ax, 'Export')

    def on_export(event):
        for ctrl in [cb_ax, rb_ax, color_ax, style_ax, marker_ax, export_ax]:
            ctrl.set_visible(False)
        canvas.draw_idle()

        fname = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG", "*.png"), ("PDF", "*.pdf"), ("SVG", "*.svg")],
            title="Plot speichern"
        )

        if fname:
            fig.savefig(fname, dpi=300, bbox_inches='tight')

        for ctrl in [cb_ax, rb_ax, color_ax, style_ax, marker_ax, export_ax]:
            ctrl.set_visible(True)
        canvas.draw_idle()

    export_btn.on_clicked(on_export)

    # 11) Close-Handler: OHNE plt.close('all')
    def on_close():
        plt.close(fig)  # Nur diese Figure schließen
        root.quit()
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_close)

    # 12) Start Tk-Eventloop
    tk.mainloop()
    # WICHTIG: Nichts nach mainloop() - kein plt.close('all')!
