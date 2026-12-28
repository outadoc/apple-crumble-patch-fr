using System.Collections.Generic;
using System.IO;
using System.Linq;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using HarmonyLib;
using UnityEngine;

namespace AppleCrumbleFR
{
    [BepInPlugin(Guid, "Apple Crumble - Traduction française", Version)]
    public class Plugin : BaseUnityPlugin
    {
        public const string Guid = "fr.applecrumble.translation";
        public const string Version = "0.0.1";

        /// <summary>Name shown in the language menu. Also the key saved in the settings file.</summary>
        public const string LanguageName = "Français";
        public const string LanguageId = "fr";

        internal static ManualLogSource Log;
        internal static string DataDir;
        internal static ConfigEntry<bool> LogMissingKeys;

        private void Awake()
        {
            Log = Logger;
            DataDir = Path.Combine(Path.GetDirectoryName(Info.Location), LanguageId);
            LogMissingKeys = Config.Bind("Debug", "LogMissingKeys", false,
                "Log every UI / dialogue key that has no French translation (once per key).");

            new Harmony(Guid).PatchAll(typeof(Plugin).Assembly);
            Log.LogInfo($"Loaded, data dir: {DataDir}");
        }
    }

    [HarmonyPatch(typeof(LocalizationService), nameof(LocalizationService.LoadAvailableLanguages))]
    internal static class AddLanguagePatch
    {
        private static void Postfix()
        {
            var service = MainService.Instance.LanguageService;
            var shipped = service.Languages ?? new List<LanguageData>();
            Plugin.Log.LogInfo("Languages shipped with the game: " +
                (shipped.Count == 0 ? "(none)" : string.Join(", ", shipped.Select(l => $"{l.NameKey} [{l.Identifier}]"))));

            if (LocalizationService._languageData.ContainsKey(Plugin.LanguageName))
            {
                Plugin.Log.LogWarning($"{Plugin.LanguageName} is already registered, skipping.");
                return;
            }

            var data = LoadLanguageData();
            if (data == null) return;

            LocalizationService.AvailableLanguages.Add(data.NameKey);
            LocalizationService._languageData.Add(data.NameKey, data);
            if (service.Languages == null) service.Languages = new List<LanguageData>();
            service.Languages.Add(data);
            Plugin.Log.LogInfo($"Registered {data.NameKey}: {data.DialogueFiles.Count} dialogue file(s).");

            ShowLanguageButtons();
        }

        /// <summary>
        /// The game ships with its language row (Settings > General > LanguageButton)
        /// switched off, since only English exists. Turn it back on and make sure
        /// the menu's keyboard/gamepad navigation list includes it.
        /// </summary>
        private static void ShowLanguageButtons()
        {
            int found = 0;
            foreach (var button in Resources.FindObjectsOfTypeAll<SettingsMenuLanguageButton>())
            {
                if (!button.gameObject.scene.IsValid()) continue; // skip prefabs
                found++;
                button.gameObject.SetActive(true);

                var menu = button.GetComponentInParent<AllTheBees.InputSystem.VerticalListMenu>(true);
                if (menu == null)
                {
                    Plugin.Log.LogWarning($"Language button '{HierarchyPath(button.transform)}' has no VerticalListMenu parent.");
                    continue;
                }
                if (menu.buttons.Contains(button))
                {
                    Plugin.Log.LogInfo($"Enabled language button '{HierarchyPath(button.transform)}' (already in menu list).");
                    continue;
                }

                // Insert before the first listed button that comes after it on screen (sibling order).
                int sibling = button.transform.GetSiblingIndex();
                int index = menu.buttons.FindIndex(b => b != null && b.transform.parent == button.transform.parent
                                                        && b.transform.GetSiblingIndex() > sibling);
                if (index < 0) index = menu.buttons.Count;
                menu.buttons.Insert(index, button);
                Plugin.Log.LogInfo($"Enabled language button '{HierarchyPath(button.transform)}', inserted at menu index {index}.");
            }
            if (found == 0) Plugin.Log.LogWarning("No SettingsMenuLanguageButton found in loaded scenes.");
        }

        private static string HierarchyPath(Transform t) =>
            t.parent == null ? t.name : HierarchyPath(t.parent) + "/" + t.name;

        private static LanguageData LoadLanguageData()
        {
            string uiPath = Path.Combine(Plugin.DataDir, "ui.csv");
            if (!File.Exists(uiPath))
            {
                Plugin.Log.LogError($"Missing {uiPath}, French will not be available.");
                return null;
            }

            var data = new LanguageData
            {
                NameKey = Plugin.LanguageName,
                Identifier = Plugin.LanguageId,
                UI = MakeTextAsset(uiPath),
            };

            string dialogueDir = Path.Combine(Plugin.DataDir, "dialogue");
            if (Directory.Exists(dialogueDir))
            {
                foreach (string file in Directory.GetFiles(dialogueDir, "*.csv").OrderBy(f => f))
                    data.DialogueFiles.Add(MakeTextAsset(file));
            }
            return data;
        }

        private static TextAsset MakeTextAsset(string path)
        {
            // The game's parser calls Substring(0, 2) on every non-empty line,
            // so a 1-character line would throw. Drop those defensively.
            var lines = File.ReadAllLines(path).Where(l => l.Length != 1);
            return new TextAsset(string.Join("\n", lines.ToArray())) { name = Path.GetFileNameWithoutExtension(path) };
        }
    }

    /// <summary>
    /// The language menu shows the language name through a UI key lookup
    /// (key = language name). English UI has no "Français" key, so add it to
    /// every loaded table.
    /// </summary>
    [HarmonyPatch(typeof(LocalizationService), nameof(LocalizationService.LoadLanguage))]
    internal static class LanguageNameKeyPatch
    {
        private static readonly AccessTools.FieldRef<Dictionary<string, string>> EnglishTexts =
            AccessTools.StaticFieldRefAccess<Dictionary<string, string>>(AccessTools.Field(typeof(LocalizationService), "_englishTexts"));
        private static readonly AccessTools.FieldRef<Dictionary<string, string>> UiTexts =
            AccessTools.StaticFieldRefAccess<Dictionary<string, string>>(AccessTools.Field(typeof(LocalizationService), "_uiTexts"));

        internal static Dictionary<string, string> CurrentUi => UiTexts();

        private static void Postfix()
        {
            foreach (var dict in new[] { EnglishTexts(), UiTexts() })
            {
                if (dict != null && !dict.ContainsKey(Plugin.LanguageName))
                    dict[Plugin.LanguageName] = Plugin.LanguageName;
            }
        }
    }

    [HarmonyPatch]
    internal static class MissingKeyLogger
    {
        private static readonly HashSet<string> Seen = new HashSet<string>();

        private static bool Active =>
            Plugin.LogMissingKeys.Value && SettingsService.CurrentLanguage == Plugin.LanguageName;

        private static void Report(string kind, string key)
        {
            if (Seen.Add(kind + ":" + key))
                Plugin.Log.LogWarning($"Missing {kind} key: {key}");
        }

        [HarmonyPostfix]
        [HarmonyPatch(typeof(LocalizationService), nameof(LocalizationService.GetLocalisedText))]
        private static void Text(string key)
        {
            if (!Active || key == null) return;
            var ui = LanguageNameKeyPatch.CurrentUi;
            if (ui != null && !ui.ContainsKey(key)) Report("UI", key);
        }

        [HarmonyPostfix]
        [HarmonyPatch(typeof(LocalizationService), nameof(LocalizationService.GetLocalisedDialogue))]
        private static void Dialogue(string key, bool __result)
        {
            if (Active && !__result) Report("dialogue", key);
        }

        [HarmonyPostfix]
        [HarmonyPatch(typeof(LocalizationService), nameof(LocalizationService.GetLocalisedOption))]
        private static void Option(string conversationId, string sectionId, int optionIndex, bool __result)
        {
            if (Active && !__result) Report("option", $"{conversationId}_{sectionId}_option_{optionIndex}");
        }
    }
}
