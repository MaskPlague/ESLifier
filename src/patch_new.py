import functools
import json
import os
import hashlib
import threading
import shutil
import traceback
from concurrent.futures import ThreadPoolExecutor

from PyQt6.QtCore import pyqtSignal, QThread, QObject, QCoreApplication, Qt
from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtGui import QIcon

from scanners.scanner import scanner
from scanners.dependency_getter import dependecy_getter
from compact_form_ids import CFIDs
from main.flow import Flow
from scanners.cell_changed_scanner import cell_scanner
from patchers.file_defined_patcher_conditions import user_and_master_conditions_class
from data_holder import (_global, ESLIFIER_PNG_ICON_PATH, VORTEX_GAME_NAME, COMPACTED_AND_PATCHED_JSON, ESL_FLAGGED_JSON,
                         FILE_MASTERS_JSON, MASTER_BYTE_DATA_JSON, ORIGINAL_FILES_JSON, WINNING_FILE_HISTORY_DICT_JSON,
                         WINNING_FILES_DICT_JSON, PREVIOUSLY_COMPACTED_JSON, DEPENDENCY_DICTIONARY_JSON, DLL_DICT_JSON, 
                         ESLIFIER_DATA_FOLDER, PREVIOUSLY_ESL_FLAGGED_JSON)
from scanners.vortex_database_reader import VortexDBParser
from log_stream import (clear_and_close_log, clear_and_leave_log_open, write_error, write_normal, write_patching,
                        write_to_file)

HASH_WORKERS = 16

def is_within(path: str, root: str) -> bool:
    path = os.path.normcase(os.path.abspath(path))
    root = os.path.normcase(os.path.abspath(root))
    try:
        return os.path.commonpath([path, root]) == root
    except ValueError:
        return False

def report_failures(method):
    @functools.wraps(method)
    def wrapper(self, *args, **kwargs):
        try:
            return method(self, *args, **kwargs)
        except Exception as e:
            write_error(QCoreApplication.translate("patch_new", "Patch New failed unexpectedly."))
            write_error(e, True)
            write_to_file(traceback.format_exc())
            self.failed_signal.emit()
    return wrapper

class patch_new():
    def scan_and_find(self, main_parent):
        self.main_parent = main_parent
        if (not os.path.exists(os.path.normpath(COMPACTED_AND_PATCHED_JSON)) 
            and not os.path.exists(os.path.normpath(ESL_FLAGGED_JSON))):
            self.no_data_warning = QMessageBox()
            self.no_data_warning.setIcon(QMessageBox.Icon.Information)
            self.no_data_warning.setWindowTitle(QCoreApplication.translate("patch_new", "No Compacted/Patched Mods"))
            self.no_data_warning.setText(QCoreApplication.translate("patch_new", 
                                        "There are no existing compacted/patched mods for\n"\
                                        "ESLifier to check for new files that need patching.\n"\
                                        "Compact a mod on the Main page first. This button is for\n"\
                                        "when you install a new mod and don't feel like rebuilding\n"\
                                        "the entire output."))
            self.no_data_warning.setWindowIcon(QIcon(ESLIFIER_PNG_ICON_PATH))
            self.no_data_warning.addButton(QMessageBox.StandardButton.Ok)
            self.no_data_warning.show()
            self.main_parent.setEnabled(True)
            clear_and_close_log()
            return
        if not os.path.exists(os.path.normpath(MASTER_BYTE_DATA_JSON)):
            self.output_not_new_warning = QMessageBox()
            self.output_not_new_warning.setIcon(QMessageBox.Icon.Information)
            self.output_not_new_warning.setWindowTitle(QCoreApplication.translate("patch_new", "Output is from outdated build."))
            self.output_not_new_warning.setText(QCoreApplication.translate("patch_new", 
                                                "ESLifier cannot find the file master_byte_data.json\n"\
                                                "in %0, this is likely because the current\n"\
                                                "ESLifier output was made on a version older than v0.12.0.\n"\
                                                "This button needs an output made from v0.12.0+.").replace("%0", ESLIFIER_DATA_FOLDER))
            self.output_not_new_warning.setWindowIcon(QIcon(ESLIFIER_PNG_ICON_PATH))
            self.output_not_new_warning.addButton(QMessageBox.StandardButton.Ok)
            self.output_not_new_warning.show()
            self.main_parent.setEnabled(True)
            clear_and_close_log()
            return
        self.mod_manager_mode: bool = _global.mod_manager_mode
        self.update_header: bool = _global.update_header
        self.generate_cell_master = _global.generate_cell_master

        self.patch_new_scan_thread = QThread()
        self.scanner_worker = PatchNewScannerWorker(self.main_parent)
        self.scanner_worker.moveToThread(self.patch_new_scan_thread)
        self.scanner_worker.delete_confirmed_signal.connect(self.scanner_worker.delete_files, Qt.ConnectionType.QueuedConnection)
        self.scanner_worker.new_files_requested_signal.connect(self.scanner_worker.detect_new_files, Qt.ConnectionType.QueuedConnection)
        self.patch_new_scan_thread.started.connect(self.scanner_worker.detect_changes)
        self.scanner_worker.finished_signal.connect(self.completed_scan)
        self.scanner_worker.finished_signal.connect(self.patch_new_scan_thread.quit)
        self.scanner_worker.delete_confirmation_signal.connect(self.create_delete_message)
        self.scanner_worker.rescan_signal.connect(self.start_rescan)
        #self.scanner_worker.failed_signal.connect(self.task_failed)
        #self.scanner_worker.failed_signal.connect(self.patch_new_scan_thread.quit)
        self.patch_new_scan_thread.start()

    def create_delete_message(self, text, files_to_delete, winning_file_history_dict, only_remove, compacted_and_patched, esl_flagged):
        self.delete_message = QMessageBox()
        self.delete_message.setWindowTitle(QCoreApplication.translate("patch_new", 'Delete %1 files?').replace("%1", str(len(files_to_delete))))
        self.delete_message.setText(text)
        self.delete_message.addButton(QMessageBox.StandardButton.Abort)
        self.delete_message.addButton(QMessageBox.StandardButton.Ok)
        def accept():
            self.delete_message.hide()
            self.scanner_worker.delete_confirmed_signal.emit(files_to_delete, winning_file_history_dict, only_remove, compacted_and_patched, esl_flagged)
            return
        def reject():
            self.delete_message.hide()
            self.patch_new_scan_thread.quit()
            self.main_parent.setEnabled(True)
            self.main_parent.calculate_stats()
            write_normal(QCoreApplication.translate("patch_new", 'User canceled Patch New file deletion, aborting.'))
            clear_and_close_log()
            return
        self.delete_message.accepted.connect(accept)
        self.delete_message.rejected.connect(reject)
        self.delete_message.show()
    
    def completed_scan(self, mod_list, new_dependencies, new_files, hash_mismatch_num, file_conflict_num, skse_warnings):
        self.mod_list = mod_list
        self.new_dependencies = new_dependencies
        self.new_files = new_files
        self.hash_mismatch_num = hash_mismatch_num
        self.file_conflict_num = file_conflict_num
        if len(skse_warnings) > 0:
            text = (QCoreApplication.translate("patch_new",
                    'The following mods have been compacted by ESLifier and have a dll that references their name.'\
                    'These mods are likely referenced by a Form ID look up which means if the Form ID has been changed'\
                    'by ESLifier, the SKSE dll may not function correctly. Mods:'))
            for mod, dlls in skse_warnings:
                text += '\n' + QCoreApplication.translate("patch_new", 'Mod: ') + mod
                text += '\n    ' + QCoreApplication.translate("patch_new", 'DLLs: ')
                for i, dll in enumerate(dlls):
                    text += dll
                    if i < len(dlls) - 1:
                        text += '\n\t'
            QMessageBox.warning(None, QCoreApplication.translate("patch_new", "Compacted mod referenced in SKSE dll."), text)
        if len(self.mod_list) == 0:
            clear_and_close_log()
            self.create_completion_message(0)
            self.main_parent.setEnabled(True)
        else:
            self.patch_new_plugins_and_files()

    def patch_new_plugins_and_files(self):
        self.patch_new_thread = QThread()
        self.patch_worker = PatchNewWorker(self.mod_list, self.new_dependencies, self.new_files)
        self.patch_worker.moveToThread(self.patch_new_thread)
        self.patch_new_thread.started.connect(self.patch_worker.patch_new_files)
        self.patch_worker.finished_signal.connect(self.finished_patching)
        self.patch_worker.finished_signal.connect(self.patch_new_thread.quit)
        #self.patch_worker.failed_signal.connect(self.task_failed)
        #self.patch_worker.failed_signal.connect(self.patch_new_thread.quit)
        self.patch_new_thread.start()

    def task_failed(self):
        clear_and_close_log()
        self.main_parent.setEnabled(True)
        self.main_parent.calculate_stats()
        QMessageBox.warning(None, QCoreApplication.translate("patch_new", "Patch New Failed"),
                            QCoreApplication.translate("patch_new", "Patch New hit an unexpected error and stopped. "\
                                                                   "Please check the ESLifier log for details."))

    def start_rescan(self, only_remove: bool):
        self.main_parent.flow = Flow.PATCH_NEW_REMOVE_ONLY if only_remove else Flow.PATCH_NEW
        self.main_parent.scan()

    def finished_patching(self, new_file_num):
        write_normal(QCoreApplication.translate("patch_new", 'Finished Patching New or Changed Dependencies and Files'))
        clear_and_close_log()
        self.create_completion_message(new_file_num)
        self.main_parent.setEnabled(True)

    def create_completion_message(self, new_file_num):
        self.patch_new_complete_message = QMessageBox()
        self.patch_new_complete_message.setWindowTitle(QCoreApplication.translate("patch_new", "Patch New Done"))
        self.patch_new_complete_message.setIcon(QMessageBox.Icon.Information)
        self.patch_new_complete_message.setWindowIcon(QIcon(ESLIFIER_PNG_ICON_PATH))
        if new_file_num > 0:
            text = QCoreApplication.translate("patch_new", "%1 new files that needed patching have been patched.").replace("%1", str(new_file_num))
        else:
            text = QCoreApplication.translate("patch_new", 'No new files that need patching have been found.')
            if self.mod_manager_mode != 0 and self.file_conflict_num > 0:
                text += '\n   ' + QCoreApplication.translate("patch_new", '(or they were patched due to a conflict change)')
        if self.hash_mismatch_num > 0:
            text += '\n' + QCoreApplication.translate("patch_new", '%1 files had hash mismatches and were corrected.').replace("%1", str(self.hash_mismatch_num))
        else:
            text += '\n' + QCoreApplication.translate("patch_new", 'No files with a hash mismatched were found.')
        if self.mod_manager_mode != 0:
            if self.file_conflict_num > 0:
                text += '\n' + QCoreApplication.translate("patch_new", '%1 files had winning conflicts change and were corrected.').replace("%1", str(self.file_conflict_num))
            else:
                text += '\n' + QCoreApplication.translate("patch_new", 'No files with a winning conflict change were found.')
        self.patch_new_complete_message.setText(text)
        self.patch_new_complete_message.addButton(QMessageBox.StandardButton.Ok)
        self.patch_new_complete_message.accepted.connect(self.patch_new_complete_message.hide)
        self.patch_new_complete_message.show()
        self.main_parent.calculate_stats()

    def finished_rebuilding(self):
        self.scanner_worker.new_files_requested_signal.emit()

class PatchNewScannerWorker(QObject):
    finished_signal = pyqtSignal(list, dict, dict, int, int, list)
    delete_confirmation_signal = pyqtSignal(str, list, dict, bool, dict, list)
    #failed_signal = pyqtSignal()
    rescan_signal = pyqtSignal(bool)
    delete_confirmed_signal = pyqtSignal(list, dict, bool, dict, list)
    new_files_requested_signal = pyqtSignal()
    def __init__(self, main_parent):
        super().__init__()
        self.output_folder_name: str = _global.output_folder_name
        self.output_path: str = _global.output_folder_joined_path
        self.mod_manager_mode: bool = _global.mod_manager_mode
        self.hash_mismatches = []
        self.conflict_changes = []
        self.lock = threading.Lock()
        self.main_parent = main_parent

    #@report_failures
    def detect_changes(self):
        write_normal(self.tr('Scanning All Files:'))
        scanner.scan(False)
        write_normal(self.tr('Getting Dependencies'))
        dependecy_getter.scan()
        try:
            if os.path.exists(COMPACTED_AND_PATCHED_JSON):
                with open(COMPACTED_AND_PATCHED_JSON, 'r', encoding='utf-8') as f:
                    compacted_and_patched: dict[str, set[str]] = {k: set(v) for k, v in json.load(f).items()}
            else:
                compacted_and_patched: dict[str, set[str]] = {}
            if os.path.exists(ESL_FLAGGED_JSON):
                with open(ESL_FLAGGED_JSON, 'r', encoding='utf-8') as f:
                    esl_flagged = json.load(f)
                    esl_flagged_lowered_set: set[str] = set(flagged.lower() for flagged in esl_flagged)
            else:
                esl_flagged = []
                esl_flagged_lowered_set: set[str] = set()
            with open(FILE_MASTERS_JSON, 'r', encoding='utf-8') as f:
                file_masters: dict[str, list[str]] = json.load(f)
            with open(DEPENDENCY_DICTIONARY_JSON, 'r', encoding='utf-8') as f: 
                dependencies: dict[str, list[str]] = json.load(f)
            if os.path.exists(WINNING_FILE_HISTORY_DICT_JSON):
                with open(WINNING_FILE_HISTORY_DICT_JSON, 'r', encoding='utf-8') as f:
                    winning_file_history_dict: dict[str, list[str]] = json.load(f)
            else:
                winning_file_history_dict: dict[str, list[str]] = {}
            if os.path.exists(WINNING_FILES_DICT_JSON):
                with open(WINNING_FILES_DICT_JSON, 'r', encoding='utf-8') as f:
                    winning_files_dict: dict[str, (str, list[str])] = json.load(f)
            else:
                winning_files_dict: dict[str, (str, list[str])] = {}
        except Exception as e:
            write_error(self.tr("Issue reading an %0 file.").replace("%0", ESLIFIER_DATA_FOLDER))
            write_error(e, True)
            self.finished_signal.emit([],{},{},0,0,[])
            return

        self.hash_mismatches.clear()
        write_normal(self.tr('Detecting Hash Changes...'))
        if os.path.exists(ORIGINAL_FILES_JSON):
            with open(ORIGINAL_FILES_JSON, 'r', encoding='utf-8') as f:
                original_plugins_dict: dict = json.load(f)
                original_plugins_hash_map = [values for key, values in original_plugins_dict.items()]
            with ThreadPoolExecutor(max_workers=HASH_WORKERS) as pool:
                list(pool.map(lambda item: self.compare_previous_hash_to_current(*item), original_plugins_hash_map))

        write_normal(self.tr('Found %0 Hash changes.').replace("%0", str(len(self.hash_mismatches))))

        self.conflict_changes.clear()
        if self.mod_manager_mode != 0:
            write_normal(self.tr('Detecting Conflict Changes...'))
            if len(winning_file_history_dict) > 0:
                for rel_path, prev_mod in winning_file_history_dict.copy().items():
                    (mod_name, full_path) = winning_files_dict.get(rel_path, (None, None))
                    if mod_name != None and mod_name != prev_mod:
                        self.conflict_changes.append((rel_path, full_path, 'c'))
                    elif mod_name == None:
                        self.conflict_changes.append((rel_path, os.path.join(self.output_path, rel_path), 'c'))
            
            write_normal(self.tr('Found %0 Conflict Changes.').replace("%0", str(len(self.conflict_changes))))

        if len(self.hash_mismatches) > 0 or len(self.conflict_changes) > 0:
            actual_cases_output_files = {}
            for files in file_masters.values():
                for file in files:
                    rel_path = _global.get_rel_path(file)
                    if rel_path.lower() not in actual_cases_output_files:
                        actual_cases_output_files[rel_path.lower()] = os.path.join(self.output_path, rel_path)

            for deps in dependencies.values():
                for dep in deps:
                    rel_path = _global.get_rel_path(dep)
                    if rel_path.lower() not in actual_cases_output_files:
                        actual_cases_output_files[rel_path.lower()] = os.path.join(self.output_path, rel_path)

            for flagged in esl_flagged:
                if flagged.lower() not in actual_cases_output_files:
                    actual_cases_output_files[flagged.lower()] = os.path.join(self.output_path, flagged)
        
        with open(PREVIOUSLY_COMPACTED_JSON, 'w', encoding='utf-8') as f:
            previously_compacted = [key for key in compacted_and_patched.keys()]
            json.dump(previously_compacted, f, ensure_ascii=False, indent=4)

        with open(PREVIOUSLY_ESL_FLAGGED_JSON, 'w', encoding='utf-8') as f:
            json.dump(esl_flagged, f, ensure_ascii=False, indent=4)

        files_to_remove = set()
        temp_list: list[tuple[str, str, str]] = self.conflict_changes.copy()
        if len(self.hash_mismatches) > 0:
            temp_rel_paths = set(rel_path for rel_path, x, y in self.conflict_changes)
            for rel_path, full_path in self.hash_mismatches:
                if rel_path not in temp_rel_paths:
                    temp_rel_paths.add(rel_path)
                    temp_list.append((rel_path.lower(), full_path, 'h'))
            
        only_remove = True
        if len(temp_list) > 0:
            for rel_path, full_path, source in temp_list:
                added_to_list = False
                for compacted, patched in compacted_and_patched.copy().items():
                    if rel_path == compacted.lower():
                        output_cased = actual_cases_output_files.get(rel_path, None)
                        if output_cased != None and output_cased not in files_to_remove:
                            files_to_remove.add(output_cased)
                            added_to_list = True
                            if source == 'h':
                                only_remove = False
                            for patched_rel_path in patched:
                                patched_output_cased = actual_cases_output_files.get(patched_rel_path, None)
                                if patched_output_cased != None and patched_output_cased not in files_to_remove:
                                    files_to_remove.add(patched_output_cased)
                                    only_remove = False
                        elif output_cased == None and full_path not in files_to_remove and is_within(full_path, self.output_path):
                            files_to_remove.add(full_path)
                            added_to_list = True
                            if source == 'h':
                                only_remove = False
                            for patched_rel_path in patched:
                                patched_output_cased = actual_cases_output_files.get(patched_rel_path, None)
                                if patched_output_cased != None and patched_output_cased not in files_to_remove:
                                    files_to_remove.add(patched_output_cased)
                                    only_remove = False
                        compacted_and_patched.pop(compacted)

                    if rel_path in patched:
                        output_cased = actual_cases_output_files.get(rel_path, None)
                        if output_cased != None and output_cased not in files_to_remove:
                            files_to_remove.add(output_cased)
                            only_remove = False
                            added_to_list = True
                        elif output_cased == None and full_path not in files_to_remove and is_within(full_path, self.output_path):
                            files_to_remove.add(full_path)
                            added_to_list = True
                        compacted_and_patched[compacted].remove(rel_path)
                
                if rel_path in esl_flagged_lowered_set:
                    output_cased = actual_cases_output_files.get(rel_path, None)
                    if output_cased != None and output_cased not in files_to_remove:
                        files_to_remove.add(output_cased)
                        added_to_list = True
                        only_remove = False
                    esl_flagged.remove(os.path.basename(output_cased))
                
                if not added_to_list and is_within(full_path, self.output_path):
                    files_to_remove.add(full_path)
        if len(files_to_remove) > 0:
            clear_and_leave_log_open()
            self.delete_and_patch_changed(files_to_remove, only_remove, winning_file_history_dict, compacted_and_patched, esl_flagged)
        else:
            self.detect_new_files()
    
    def delete_and_patch_changed(self, files_to_remove: list[str], only_remove: bool,
                                  winning_file_history_dict: dict[str, list[str]], compacted_and_patched: dict[str,set[str]],
                                  esl_flagged: list[str]):
        write_normal(self.tr("Confirming files that need deleting..."))
        counter = 0
        plugins_to_delete = []
        files_that_exist_to_delete = []
        for file in files_to_remove:
            if os.path.exists(file) and is_within(file, self.output_path):
                counter += 1
                files_that_exist_to_delete.append(file)
                if file.lower().endswith(('.esp','.esm','.esl')):
                    plugins_to_delete.append(os.path.basename(file))

        if counter > 0:
            number_of_plugins_to_delete = len(plugins_to_delete)
            text = self.tr("Continuing will delete %1 files from ESLifier's output").replace("%1", str(counter))
            if number_of_plugins_to_delete > 0:
                text +=  self.tr(" of which %1 are game plugins. ").replace("%1", str(number_of_plugins_to_delete))
            else:
                text += ". "
            text += self.tr("This action is destructive and cannot be undone. If you have made any edits to files in the ESLifier "\
                    "Output it is not advised to do so nor to continue.\nAre you sure you want to continue?")

            if number_of_plugins_to_delete > 0:
                if number_of_plugins_to_delete > 10:
                    text += '\n' + self.tr('Some plugins that will be deleted include:')
                else:
                    text += '\n' + self.tr('The plugins that will be deleted are:')
                count = 0
                for plugin in plugins_to_delete:
                    if count < 10:
                        text += f'\n - {plugin}'
                        count += 1
                    else:
                        break
                if number_of_plugins_to_delete > 10:
                    text += '\n' + self.tr('and %1 more...').replace("%1", str(number_of_plugins_to_delete - count))
            self.delete_confirmation_signal.emit(text, files_that_exist_to_delete, winning_file_history_dict, only_remove, compacted_and_patched, esl_flagged)
        else:
            self.delete_files(files_that_exist_to_delete, winning_file_history_dict, only_remove, compacted_and_patched, esl_flagged)

    #@report_failures
    def delete_files(self, files_to_remove: list[str], winning_file_history_dict: dict[str, list[str]], only_remove: bool, 
                     compacted_and_patched: dict[str,set[str]], esl_flagged: list[str]):
        with open(COMPACTED_AND_PATCHED_JSON, 'w', encoding='utf-8') as f:
            dumpable_compacted_and_patched = {k:list(v) for k, v in compacted_and_patched.items()}
            json.dump(dumpable_compacted_and_patched, f, ensure_ascii=False, indent=4)
        with open(ESL_FLAGGED_JSON, 'w', encoding='utf-8') as f:
            json.dump(esl_flagged, f, ensure_ascii=False, indent=4)
        with open(ORIGINAL_FILES_JSON, 'r', encoding='utf-8') as f:
            original_files: dict[str, list[str]] = json.load(f)
        deleted_count = 0
        if _global.mod_manager_mode == 1 and _global.vortex_restore_backups:
            gamedata = VortexDBParser.get_section(f"settings###gameMode###discovered###{VORTEX_GAME_NAME}")
            game_folder_path = os.path.normpath(os.path.join(gamedata.get('path'), "Data"))

            for file in files_to_remove:
                if os.path.exists(file):
                    rel_path = os.path.relpath(file, self.output_path)
                    data_folder_file_path = os.path.join(game_folder_path, rel_path)
                    vortex_backup_path = data_folder_file_path + '.vortex_backup'
                    if os.path.exists(vortex_backup_path) and os.path.samefile(file, data_folder_file_path):
                        os.remove(data_folder_file_path)
                        shutil.copy(vortex_backup_path, data_folder_file_path)
                    os.remove(file)
                    deleted_count += 1

                cased_rel_path:str = _global.get_rel_path(file)
                if cased_rel_path.lower() in winning_file_history_dict:
                    winning_file_history_dict.pop(cased_rel_path.lower())
                if cased_rel_path.lower() in original_files:
                    original_files.pop(cased_rel_path.lower())
        else:
            for file in files_to_remove:
                if os.path.exists(file):
                    os.remove(file)
                    deleted_count += 1

                cased_rel_path:str = _global.get_rel_path(file)
                if cased_rel_path.lower() in winning_file_history_dict:
                    winning_file_history_dict.pop(cased_rel_path.lower())
                if cased_rel_path.lower() in original_files:
                    original_files.pop(cased_rel_path.lower())

        with open(WINNING_FILE_HISTORY_DICT_JSON, 'w', encoding='utf-8') as f:
            json.dump(winning_file_history_dict, f, ensure_ascii=False, indent=4)
        with open(ORIGINAL_FILES_JSON, 'w', encoding='utf-8') as f:
            json.dump(original_files, f, ensure_ascii=False, indent=4)
        clear_and_leave_log_open()
        self.rescan_signal.emit(only_remove)

    #@report_failures
    def detect_new_files(self):
        if not os.path.exists(COMPACTED_AND_PATCHED_JSON):
            self.finished_signal.emit([],{},{},0,0,[])
            return
        write_normal('')
        write_normal(self.tr('Getting New Dependencies and Files'))
        try:
            with open(COMPACTED_AND_PATCHED_JSON, 'r', encoding='utf-8') as f:
                compacted_and_patched: dict[str, list[str]] = json.load(f)
            with open(FILE_MASTERS_JSON, 'r', encoding='utf-8') as f:
                file_masters: dict[str, list[str]] = json.load(f)
            with open(DEPENDENCY_DICTIONARY_JSON, 'r', encoding='utf-8') as f: 
                dependencies: dict[str, list[str]] = json.load(f)
            with open(DLL_DICT_JSON, 'r', encoding='utf-8') as f:
                dll_dict: dict[str, list[str]] = json.load(f)
        except Exception as e:
            write_error(self.tr('Failed to find a required dictionary.'))
            write_error(e, True)
            self.finished_signal.emit([],{},{},0,0,[])
            return

        new_files: dict[str, list[str]] = {}
        new_dependencies: dict[str, list[str]] = {}
        for master, patched_files in compacted_and_patched.items():
            file_masters_list = []
            dependencies_list = []
            if master.lower() in file_masters: 
                file_masters_list = file_masters[master.lower()]
            if master.lower() in dependencies: 
                dependencies_list = dependencies[master.lower()]
            
            patched_files = set(patched_files)
            for file in file_masters_list:
                rel_path = _global.get_rel_path(file)
                if rel_path.lower() not in patched_files: 
                    if master not in new_files:
                        new_files[master] = []
                    new_files[master].append(file)

            for file in dependencies_list:
                rel_path = _global.get_rel_path(file)
                if rel_path.lower() not in patched_files: 
                    if master not in new_dependencies:
                        new_dependencies[master] = []
                    new_dependencies[master].append(file)

        mod_list = [master for master in new_dependencies]
        mod_list_set_copy = set(mod_list)
        mod_list.extend([file for file in new_files if file not in mod_list_set_copy])

        compacted_lowered = set(key.lower() for key in compacted_and_patched)
        mod_list_lowered = set(mod.lower() for mod in mod_list)
        skse_warnings = []
        for mod, dlls in dll_dict.items():
            if mod in compacted_lowered and mod not in mod_list_lowered:
                skse_warnings.append((mod, [os.path.basename(dll) for dll in dlls]))
        self.finished_signal.emit(mod_list, new_dependencies, new_files, len(self.hash_mismatches), len(self.conflict_changes), skse_warnings)
        return

    def compare_previous_hash_to_current(self, file, original_hash):
        if os.path.exists(file):
            try:
                with open(file, 'rb') as f:
                    current_hash = hashlib.file_digest(f, 'sha256').hexdigest()
            except OSError as e:
                write_error(self.tr("Failed to hash %0").replace("%0", file))
                write_error(e, True)
                return
            if current_hash != original_hash:
                with self.lock:
                    self.hash_mismatches.append((_global.get_rel_path(file), file))

class PatchNewWorker(QObject):
    finished_signal = pyqtSignal(int)
    #failed_signal = pyqtSignal()
    def __init__(self, files: list, dependencies_dictionary: dict, file_dictionary: dict):
        super().__init__()
        self.files = files
        self.dependencies_dictionary = dependencies_dictionary
        self.file_dictionary = file_dictionary

    #@report_failures
    def patch_new_files(self):
        total = len(self.files)
        count = 0
        if len(self.files) > 0 and len(self.dependencies_dictionary) > 0:
            write_normal('')
            write_normal(QCoreApplication.translate("patch_new", 'Checking if New CELLs are Changed...'))
            cell_scanner.scan_new_dependents(self.files, self.dependencies_dictionary)
        clear_and_leave_log_open()
        original_files: dict = self.get_from_file(ORIGINAL_FILES_JSON)
        winning_files_dict: dict = self.get_from_file(WINNING_FILES_DICT_JSON)
        master_byte_data: dict = self.get_from_file(MASTER_BYTE_DATA_JSON)
        winning_file_history_dict = {}
        compacted_and_patched = {}
        additional_file_patcher_conditions = user_and_master_conditions_class()
        cfids = CFIDs(None, original_files, winning_files_dict, winning_file_history_dict, 
                      compacted_and_patched, master_byte_data, [], additional_file_patcher_conditions)
        if _global.hash_output:
            write_normal(self.tr("Hashing any existing files for changes..."))
            cfids.hash_output_files([], True)
            clear_and_leave_log_open()
        patching_str = self.tr("%0% Patching: %1/%2").replace("%0", "{0}").replace("%1", "{1}").replace("%2", "{2}")
        for file in self.files:
            count +=1
            percent = round((count/total)*100,1)
            write_patching(int(percent), patching_str.format(percent, count, total))
            dependents = []
            if file in self.dependencies_dictionary:
                dependents = self.dependencies_dictionary[file]
            cfids.patch_new(file, dependents, self.file_dictionary)
        all_patched = set()
        for files in self.dependencies_dictionary.values():
            all_patched.update(files)
        for files in self.file_dictionary.values():
            all_patched.update(files)
        write_normal(self.tr('Saving Data...'))
        cfids.save_data()
        if _global.hash_output:
            write_normal(self.tr('Hashing output files for checking later changes...'))
            cfids.hash_output_files([], True)
        self.finished_signal.emit(len(all_patched))
        return

    def get_from_file(self, file: str) -> dict:
        try:
            with open(file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except:
            data = {}
        return data