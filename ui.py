import threading
from functools import partial
from tkinter import *
from tkinter import ttk, messagebox
from typing import TypedDict, Callable
import tkinter as tk

import config
import installer
import launcher
import util
from util import LaunchProfile

root = None
dropdown: ttk.Combobox

def create_main_window():
    global root
    global dropdown

    def get_profile() -> LaunchProfile | None:
        profile = util.get_launch_profile_by_name(selected_profile.get())
        if profile is None:
            messagebox.showerror(title="Error", message="Launch profile not found")
            return None
        return profile

    def handle_play_button():
        profile = get_profile()
        if profile is None:
            return
        threading.Thread(target=install_and_launch, args=[profile]).start()

    def edit_button_pressed():
        create_edit_window(util.get_launch_profile_by_name(selected_profile.get()))

    root = Tk()
    root.title(config.LAUNCHER_NAME)
    frm = ttk.Frame(root, padding=20)
    frm.grid()
    ttk.Label(frm, text="TruckLauncher").grid(column=0, row=0, columnspan=2)
    selected_profile = StringVar()
    dropdown = ttk.Combobox(frm, textvariable=selected_profile)
    dropdown.grid(column=0, row=1, padx=5, pady=5)
    refresh_dropdown_values()
    ttk.Button(frm, text="Launch", command=handle_play_button).grid(column=0, row=3, padx=5, pady=5, columnspan=2)
    ttk.Button(frm, text="Quit", command=root.destroy).grid(column=0, row=4, padx=5, pady=5, columnspan=2) # TODO: change action to better handle shutdown
    ttk.Button(frm, text="Add", command=create_edit_window).grid(column=1, row=1, padx=5, pady=5)
    ttk.Button(frm , text="Edit", command=edit_button_pressed).grid(column=0, row=2, padx=5, pady=5, columnspan=2)

    create_signin_window()

    root.mainloop()

signin_window: Toplevel | None = None
def create_signin_window():
    global signin_window
    signin_window = Toplevel(root)
    signin_window.title("Sign in")
    signin_window.attributes("-topmost", True)

    frame = tk.Frame(signin_window, bd=1)
    frame.pack()

    tk.Label(frame, text="Signing in...").pack()
    signin_window.update()


def destroy_signin_window():
    global signin_window
    if signin_window is not None:
        signin_window.destroy()
    root.lift()

def refresh_dropdown_values():
    if dropdown:
        dropdown['values'] = [v.profile_name for v in sorted(util.get_launch_profiles(), key=lambda v: v.last_use_time, reverse=True)]
        if len(dropdown['values']) > 0:
            dropdown.current(0)

def create_edit_window(profile: LaunchProfile | None = None):
    edit_window = Toplevel(root)
    edit_window.title("Edit Installation" if profile else "Add Installation")
    for col in range(2):
        edit_window.columnconfigure(col, weight=1, uniform="equal_cols")
    ttk.Label(edit_window, text="Profile name:").grid(column=0, row=0, padx=5, pady=5)
    name_entry = ttk.Entry(edit_window, width=20)
    name_entry.grid(column=1, row=0, padx=5, pady=5)
    tabs = ttk.Notebook(edit_window)
    tabs.grid(row=2, column=0, columnspan=2, padx=5, pady=5)

    def open_profile_directory():
        if profile is None:
            return
        util.open_file_explorer(profile.game_dir(), True)

    if not profile:
        ttk.Label(edit_window, text="Import settings from: ").grid(row=1, column=0, padx=5, pady=5)
        import_settings = ttk.Combobox(edit_window, values=["Don't import"] + [p.profile_name for p in util.get_launch_profiles()])
        import_settings.grid(row=1, column=1, padx=5, pady=5)
        import_settings.current(0)
    else:
        ttk.Button(edit_window, text="Open game directory...", command=open_profile_directory).grid(column=0, row=1, padx=5, pady=5, columnspan=2)

    class LoaderTab(ttk.Frame):
        install_command: Callable[[], str]

    class TabField(TypedDict, total=False):
        name: str
        id: str
        values: list
        selection_event: Callable[[Event, list[ttk.Combobox]], object] | None

    def add_tab(tab_name: str, fields: list[TabField], install_command: Callable[..., str]) -> LoaderTab:
        tab = LoaderTab(tabs, padding=20)
        tabs.add(tab, text=tab_name)
        dropdowns: list[ttk.Combobox] = []
        for i, field in enumerate(fields):
            ttk.Label(tab, text=field.get("name", "")).grid(column=0, row=i, padx=5, pady=5)
            values = field.get("values", [])
            field_dropdown = ttk.Combobox(tab, name=field.get("id", ""), values=values)
            field_dropdown.grid(column=1, row=i, padx=5, pady=5)
            dropdowns.append(field_dropdown)
            if len(values) > 0:
                field_dropdown.current(0)
            if field.get("selection_event") is not None:
                field_dropdown.bind("<<ComboboxSelected>>", partial(lambda f, d, e: f.get("selection_event")(e, d), field, dropdowns))
        tab.install_command = lambda: install_command(*[d.get() for d in dropdowns])

        return tab

    forge_versions = util.get_forge_versions()

    def update_forge_loaders_dropdown(_, dropdowns: list[ttk.Combobox]):
        dropdowns[1]['values'] = util.sort_versions(forge_versions.get(dropdowns[0].get(), []))
        if len(dropdowns[1]['values']) > 0:
            dropdowns[1].current(0)

    # noinspection PyTypeChecker
    vanilla_tab = add_tab("Vanilla", [{"name": "Minecraft Version", "id": "mc_ver", "values": [v["id"] for v in util.get_vanilla_versions_list()]}], installer.install_vanilla_json)
    forge_versions_list = util.sort_versions(list(forge_versions))
    # noinspection PyTypeChecker
    forge_tab = add_tab("Forge", [
        {"name": "Minecraft Version", "id": "mc_ver", "values": forge_versions_list, "selection_event": update_forge_loaders_dropdown},
        {"name": "Forge Version", "id": "forge_ver", "values": util.sort_versions(forge_versions.get(forge_versions_list[0], []))}
    ], installer.install_forge_json)
    # noinspection PyTypeChecker
    fabric_tab = add_tab("Fabric", [
        {"name": "Minecraft Version", "id": "mc_ver", "values": [v["version"] for v in util.get_fabric_versions_list()]},
        {"name": "Loader Version", "id": "loader_ver", "values": [v["version"] for v in util.get_fabric_loader_list()]}
    ], installer.install_fabric_json)

    def handle_install_button_click():
        profile_name = name_entry.get()
        if not profile_name.strip():
            show_error_message("Please enter a valid profile name")
            return

        active_tab: LoaderTab = tabs.nametowidget(tabs.select())
        version_id = active_tab.install_command()
        import_settings_from = util.get_launch_profile_by_name(import_settings.get())
        if not util.add_launch_profile(profile_name, version_id, import_settings_from):
            show_error_message("Profile with same name already exists")
            return

        edit_window.destroy()
        refresh_dropdown_values()
        show_success_message("Installed successfully")

    def handle_save_button_click():
        profile_name = name_entry.get()
        if not profile_name.strip():
            show_error_message("Please enter a valid profile name")
            return

        active_tab: LoaderTab = tabs.nametowidget(tabs.select())
        version_id = active_tab.install_command()

        if not util.edit_launch_profile(profile.profile_id, profile_name, version_id):
            show_error_message("Could not find specified profile")
            return

        edit_window.destroy()
        refresh_dropdown_values()
        show_success_message("Saved successfully")

    def handle_delete_button_click():
        delete = messagebox.askyesno("Delete", "Are you sure you want to delete this profile?", parent=edit_window)
        if not delete:
            return

        if not util.delete_launch_profile(profile.profile_id):
            show_error_message("Could not find specified profile")
            return

        edit_window.destroy()
        refresh_dropdown_values()
        show_success_message("Deleted successfully")

    if profile:
        name_entry.insert(0, profile.profile_name)
        if "forge" in profile.version_id:
            tabs.select(forge_tab)
            versions = util.extract_forge_version(profile.version_id)
            forge_tab.nametowidget("forge_ver").set(versions[0])
            forge_tab.nametowidget("mc_ver").set(versions[1])
        elif "fabric" in profile.version_id:
            tabs.select(fabric_tab)
            versions = util.extract_fabric_version(profile.version_id)
            fabric_tab.nametowidget("loader_ver").set(versions[0])
            fabric_tab.nametowidget("mc_ver").set(versions[1])
        else:
            tabs.select(vanilla_tab)
            vanilla_tab.nametowidget("mc_ver").set(profile.version_id)

    if profile:
        ttk.Button(edit_window, text="Delete", command=handle_delete_button_click).grid(row=3, column=0, padx=5, pady=5)
        ttk.Button(edit_window, text="Save", command=handle_save_button_click).grid(row=3, column=1, padx=5, pady=5)
    else:
        ttk.Button(edit_window, text="Install", command=handle_install_button_click).grid(row=3, column=0, columnspan=2, padx=5, pady=5)
    edit_window.mainloop()

def show_success_message(message: str):
    messagebox.showinfo("Success", message)

def show_error_message(message: str):
    messagebox.showerror("Error", message)

def install_and_launch(profile: LaunchProfile):
    if config.USERNAME is None or config.UUID is None or config.TOKEN is None:
        return
    installer.install(profile.version_id)
    launcher.launch(profile, config.USERNAME, config.UUID, config.TOKEN)