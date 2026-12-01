import os
from patchers.sse_file_patchers import patchers
from patchers.file_defined_patcher_conditions import user_and_master_conditions_class
from log_stream import write_warning
from PyQt6.QtCore import QCoreApplication

def patch_file_conditions(new_file_lower: str, new_file: str, basename: str, form_id_map: dict,
                        master_byte: bytes, updated_master_index: int, update_byte: bool, additional_conditions: user_and_master_conditions_class,
                        encoding: str):
    if 'facegeom' in new_file_lower and new_file_lower.endswith('.nif'):                    # FaceGeom mesh patching
        patchers.facegeom_mesh_patcher(basename, new_file, form_id_map)
    elif new_file_lower.endswith('.ini'):
        if new_file_lower.endswith(('_distr.ini', '_kid.ini', '_swap.ini', '_enbl.ini',     # PO3's SPID, KID, BOS, ENBL
                                    '_desc.ini', '_llos.ini', '_ipm.ini', '_mus.ini')):     # Description Framework, LLOS, IPM, MTD
            patchers.ini_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('_flm.ini'):                                           # Form List Manipulator
            patchers.ini_form_list_manipulator_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\seasons\\' in new_file_lower:                                                 # Po3's Seasons of Skyrim
            patchers.ini_seasons_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\payloadinterpreter\\' in new_file_lower:                                      # Payload Interpreter
            patchers.ini_payload_interpreter_and_dtrys_key_utils_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\dtrykeyutil\\' in new_file_lower:                                             # DtryKeyUtil
            patchers.ini_payload_interpreter_and_dtrys_key_utils_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\muimpactframework\\' in new_file_lower or '\\muskeletoneditor\\' in new_file_lower: # MU
            patchers.ini_mu_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\poisebreaker_' in new_file_lower:                                           # Poise Breaker
            patchers.ini_eq_plugin_sep_formid_patcher(basename, new_file, form_id_map, sep=':', encoding_method=encoding)
        elif '\\skypatcher\\' in new_file_lower:                                              # Sky Patcher
            patchers.ini_skypatcher_and_robcopatcher_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\valhallacombat\\' in new_file_lower:                                          # Valhalla Combat
            patchers.ini_eq_plugin_sep_formid_patcher(basename, new_file, form_id_map, sep='|', encoding_method=encoding)
        elif '\\autobody\\' in new_file_lower:                                              # AutoBody
            patchers.ini_auto_body_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\vsu\\' in new_file_lower:                                                     # VSU
            patchers.ini_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\completionistdata\\' in new_file_lower:                                       # Completionist
            patchers.ini_completionist_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'kreate\\presets' in new_file_lower:                                           # KreatE
            patchers.ini_kreate_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith(('thenewgentleman.ini', 'thenewgentleman5.ini', '_tng.ini')): # The New Gentleman
            patchers.ini_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('rememberlockpickangle.ini'):                          # Remember Lockpicking Angle - Updated
            patchers.ini_remember_lockpick_angle_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\experience\\' in new_file_lower:                                     # Experience
            patchers.ini_experience_and_knotwork_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\lightplacer\\' in new_file_lower:                                           # Light Placer
            patchers.ini_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\knotwork\\' in new_file_lower:                                       # Knotwork
            patchers.ini_experience_and_knotwork_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('\\simpleedgeremoverng.ini'):                          # Simple Edge Glow Remover NG
            patchers.ini_eq_plugin_sep_formid_patcher(basename, new_file, form_id_map, sep='|', encoding_method=encoding)
        elif new_file_lower.endswith('_nup_dist.ini'):                                      # NPCs Use Potions
            patchers.ini_npcs_use_potions_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\truehud\\' in new_file_lower:                                        # TrueHud
            patchers.ini_eq_plugin_sep_formid_patcher(basename, new_file, form_id_map, sep=':', encoding_method=encoding)
        elif '\\rules\\dyndolod' in new_file_lower:                                         # DynDOLOD Mesh Mask / Reference Rules
            patchers.ini_dyndolod_rules_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('\\knockbackplugin.ini'):                              # Knockback SKSE (For BFCO and MCO Users)
            patchers.ini_knockback_skse_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'beeingfemale\\enchantments\\' in new_file_lower or 'beeingfemale\\addon\\' in new_file_lower:
            patchers.ini_beeingfemale_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        else:                                    
            patched = additional_conditions.check_conditions(basename, new_file, new_file_lower, form_id_map, encoding_method=encoding)
            if not patched:                                           
                write_warning(QCoreApplication.translate("patcher_conditions", "Possible missing patcher for: ") + new_file)
    elif new_file_lower.endswith('_conditions.txt'):                                        # Dynamic Animation Replacer
        patchers.dynamic_animation_replacer_patcher(basename, new_file, form_id_map, encoding_method=encoding)
    elif new_file_lower.endswith('.json'):
        if new_file_lower.endswith(('config.json', 'user.json')) and 'animationreplacer\\' in new_file_lower: # Open Animation Replacer
            patchers.json_open_animation_replacer_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith(('config.json', 'keybinds.json')) and 'mcm\\config' in new_file_lower: # MCM helper
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('_srd.json'):                                          # Sound Record Distributor JSON
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\storageutildata\\' in new_file_lower:                                       # PapyrusUtil's StorageDataUtil
            patchers.json_storage_util_data_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\dynamicstringdistributor\\' in new_file_lower:                              # Dynamic String Distributor
            patchers.json_dynamic_string_distributor_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\dkaf\\' in new_file_lower:                                                  # Dynamic Key Activation Framework NG
            patchers.json_dynamic_key_activation_framework_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\dynamicarmorvariants\\' in new_file_lower:                                  # Dynamic Armor Variants
            patchers.json_dynamic_armor_variants_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\ied\\' in new_file_lower:                                                   # Immersive Equipment Display
            patchers.json_immersive_equipment_displays_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\creatures.d\\' in new_file_lower:                                           # Creature Framework
            patchers.json_jcontainer_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\spell research\\' in new_file_lower or '\\spellresearch' in new_file_lower: # Spell Research
            patchers.json_jcontainer_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\inventoryinjector\\' in new_file_lower:                                     # Inventory Injector
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\customskills\\' in new_file_lower or 'interface\\metaskillsmenu\\' in new_file_lower: # Custom Skills Framework
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\rain extinguishes fires\\' in new_file_lower:                        # Rain Extinguishes Fires
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\coreimpactframework\\' in new_file_lower:                                   # Core Impact Framework
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, sep=':', encoding_method=encoding)
        elif 'plugins\\objectimpactframework' in new_file_lower:                            # Object Impact Framework
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, sep=':', encoding_method=encoding)
        elif '\\lightplacer\\' in new_file_lower:                                           # Light Placer
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, sep='~', encoding_method=encoding)
        elif '\\skyrimunbound\\' in new_file_lower:                                         # Skyrim Unbound
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\playerequipmentmanager\\' in new_file_lower:                                # Player Equipment Manager
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\mapmarkers\\' in new_file_lower:                                            # CoMAP
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'skse\\dismemberingframework\\' in new_file_lower:                             # Dismembering Framework
            patchers.json_dismembering_framework_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif ('plugins\\obody\\obody_includes\\' in new_file_lower                          # OBody NG
              or new_file_lower.endswith('obody_presetdistributionconfig.json')):
            patchers.json_obody_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif os.path.basename(new_file_lower).startswith('shse.'):                          # Smart Harvest
            patchers.json_smart_harvest_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\rcs\\' in new_file_lower:                                            # Race Compatibility SKSE
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\perkadjuster' in new_file_lower:                                     # Perk Adjuster
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\ostim\\' in new_file_lower:                                          # OStim
            patchers.json_ostim_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('sexlabconfig.json'):                                  # SL MCM Generated config
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'sexlab\\expression_' in new_file_lower:                                       # SL expressions
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'sexlab\\animations' in new_file_lower:                                        # SL animations?
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, int_type=True, encoding_method=encoding)
        elif 'configs\\dse-soulgem-oven' in new_file_lower:                                 # SoulGem Oven
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'configs\\dse-display-model' in new_file_lower:                                # dse-display-model
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, int_type=True, encoding_method=encoding)
        elif 'plugins\\ypsfashion\\' in new_file_lower:                                     # Immersive Hair Growth and Styling
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, int_type=True, encoding_method=encoding)
        elif ('plugins\\skyrim - utility mod\\' in new_file_lower or                        # Inte's Skyrim - Utility Mod
            'plugins\\devious devices - equip\\' in new_file_lower):                        # Inte's Devious Devices - Equip
            patchers.json_skyrim_utility_mod_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\captivefollowers' in new_file_lower:                                 # Captive Followers
            patchers.json_jcontainer_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\gsp\\' in new_file_lower:                                                   # Generic Synthesis Patcher
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, sep= ':', encoding_method=encoding) 
        elif 'plugins\\dressuplovers' in new_file_lower:                                    # Dress Up Lovers
            patchers.json_dressuplovers_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('spell organizer.json'):                               # Spell Organizer's Auto Remove list
            patchers.json_jcontainer_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('plugins\\slscaler\\modforms.json'):                   # SL Scaler
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\magictweaks\\' in new_file_lower:                                    # Magic Fixes and Tweaks SKSE
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\stbactiveeffectsinfo' in new_file_lower:                             # STB Active Effects
            patchers.json_generic_plugin_sep_formid_patcher(basename, new_file, form_id_map, sep='~', encoding_method=encoding)
        elif 'skse\\alternateperspective' in new_file_lower:                                # Alternate Perspective
            patchers.json_alternate_perspective(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\sleep in lingerie\\' in new_file_lower:                              # Sleep in Lingerie
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('strangerunescompatibility.json'):                     # For whatever this json is
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\firehurtsre\\' in new_file_lower:                                    # Fire Hurts RE/NG
            patchers.json_fire_hurts_re_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'undaunted\\groups\\' in new_file_lower:                                       # Undaunted
            patchers.json_undaunted_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\achievementsdata\\' in new_file_lower:                                      # Achievement Injector
            patchers.json_achievement_injector_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif 'plugins\\rimcombat\\' in new_file_lower:                                      # Rim Combat
            patchers.json_rim_combat_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('_ligh.json') and '\\dyndolod_data\\' in new_file_lower:
            patchers.json_dyndolod_ligh_patcher(basename, new_file, form_id_map, master_byte, encoding_method=encoding)
        elif '\\luma\\' in new_file_lower:                                                  # Luma
            patchers.json_generic_formid_sep_plugin_patcher(basename, new_file, form_id_map, sep=':', encoding_method=encoding)
        elif new_file_lower.endswith('skse\\plugins\\huntedgroups.json'):                   # Hunted or Hunter
            patchers.json_generic_recursive_depth_patcher(basename, new_file, form_id_map, plugin_key="Mod", fid_key="ID", fid_start='', encoding_method=encoding)
        elif 'plugins\\uniqueregionnames\\' in new_file_lower:                              # Unique Region Names
            patchers.json_generic_recursive_depth_patcher(basename, new_file, form_id_map, plugin_key="plugin", fid_key="form_id",fid_start="0x", encoding_method=encoding)
        else:
            patched = additional_conditions.check_conditions(basename, new_file, new_file_lower, form_id_map, encoding_method=encoding)
            if not patched:                                           
                write_warning(QCoreApplication.translate("patcher_conditions", "Possible missing patcher for: ") + new_file)
    elif new_file_lower.endswith('.pex'):                                                   # Compiled script patching
        patchers.pex_patcher(basename, new_file, form_id_map, endian='big')
    elif new_file_lower.endswith('.toml'):
        if '\\_dynamicanimationcasting\\' in new_file_lower:                                # Dynamic Animation Casting (Original/NG)
            patchers.toml_dynamic_animation_casting_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\precision\\' in new_file_lower:                                             # Precision
            patchers.toml_precision_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\loki_poise\\' in new_file_lower:                                            # Loki Poise
            patchers.toml_loki_and_tdm_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\truedirectionalmovement\\' in new_file_lower:                               # TDM
            patchers.toml_loki_and_tdm_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('_avg.toml'):                                          # Actor Value Generator
            patchers.toml_actor_value_generator_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif os.path.basename(new_file_lower).startswith('yastm_'):                         # YASTM - Yet Another Soul Trap Manager
            patchers.toml_yet_another_soul_trap_manager_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        else:
            patched = additional_conditions.check_conditions(basename, new_file, new_file_lower, form_id_map, encoding_method=encoding)
            if not patched:                                           
                write_warning(QCoreApplication.translate("patcher_conditions", "Possible missing patcher for: ") + new_file)
    elif new_file_lower.endswith('.yml'):
        if '\\dbd\\configurations\\' in new_file_lower:                                     # Dynamic Body Distribution
            patchers.dbd_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif '\\plugins\\alchemyoftime\\' in new_file_lower:                                # Alchemy Of Time
            patchers.ini_formid_sep_plugin_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        else:
            patched = additional_conditions.check_conditions(basename, new_file, new_file_lower, form_id_map, encoding_method=encoding)
            if not patched:                                           
                write_warning(QCoreApplication.translate("patcher_conditions", "Possible missing patcher for: ") + new_file)
    elif new_file_lower.endswith('.yaml'):
        if new_file_lower.endswith('_srd.yaml'):                                              # Sound record distributor YAML
            patchers.sound_record_distributor_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('sexlab\\userdata\\stripping.yaml'):
            patchers.yaml_slpp_stripping_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif new_file_lower.endswith('sexlab\\userdata\\voices_npc.yaml'):
            patchers.ini_formid_sep_plugin_patcher(basename, new_file, form_id_map, sep='|', encoding_method=encoding)
        elif new_file_lower.endswith('sexlab\\schlongsofskyrim.yaml'):
            patchers.yaml_slpp_sos_patcher(basename, new_file, form_id_map, encoding_method=encoding)
        elif "sexlab\\voices" in new_file_lower:
            patchers.ini_formid_sep_plugin_patcher(basename, new_file, form_id_map, sep='|', encoding_method=encoding)
        else:
            patched = additional_conditions.check_conditions(basename, new_file, new_file_lower, form_id_map, encoding_method=encoding)
            if not patched:                                           
                write_warning(QCoreApplication.translate("patcher_conditions", "Possible missing patcher for: ") + new_file)
    elif new_file_lower.endswith('.seq'):                                                   # SEQ file patching
        patchers.seq_patcher(new_file, form_id_map, updated_master_index=updated_master_index, master_byte=master_byte, update_byte=update_byte)
    elif new_file_lower.endswith('.jslot'):                                                 # Racemenu Presets
        patchers.jslot_patcher(basename, new_file, form_id_map, encoding_method=encoding)
    elif new_file_lower.endswith('config.txt') and 'plugins\\customskill' in new_file_lower: # CSF's old txt format
        patchers.old_customskill_patcher(basename, new_file, form_id_map, encoding_method=encoding)
    elif new_file_lower.endswith('.xml'):
        if '\\fiss\\idrinth_' in new_file_lower:                                            # Idrinth's Dreams/Patchless Integration Framework
            patchers.xml_idrinth_patcher(basename, new_file, form_id_map, encoding_method=encoding)
    else:
        patched = additional_conditions.check_conditions(basename, new_file, new_file_lower, form_id_map, encoding_method=encoding)
        if not patched:                                           
            write_warning(QCoreApplication.translate("patcher_conditions", "Possible missing patcher for: ") + new_file)
