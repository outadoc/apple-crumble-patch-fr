using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
using System.Security.Cryptography;
using System.Text;
using HarmonyLib;
using TMPro;
using UnityEngine;

namespace AppleCrumbleTranslation
{
    /// <summary>
    /// Text typed into scenes with no LocalizableTMPText (credits, rebind menu,
    /// in-world screens...). lang/static.csv maps "static." + first 10 hex of the
    /// SHA-1 of the exact English text (see tools/extract.py) to its translation.
    ///
    /// A text is swapped when a TMP component is enabled, when its text is set
    /// by code, and on language change. The English is kept per component so
    /// switching back to English restores it.
    /// </summary>
    internal static class StaticText
    {
        private static Dictionary<string, string> _translations = new Dictionary<string, string>();

        /// <summary>Original English of each component we swapped.</summary>
        private static ConditionalWeakTable<TMP_Text, string> _english = new ConditionalWeakTable<TMP_Text, string>();

        private static readonly SHA1 Sha1 = SHA1.Create();
        private static readonly HashSet<string> Logged = new HashSet<string>();

        /// <summary>Set while we write a text ourselves, so the setter patches ignore it.</summary>
        private static bool _writing;

        internal static void Load(string path)
        {
            _translations = new Dictionary<string, string>();
            if (!File.Exists(path))
            {
                Plugin.Log.LogWarning($"Missing {path}, static scene text stays in English.");
                return;
            }
            foreach (string line in File.ReadAllLines(path))
            {
                if (line.Length == 0 || line.StartsWith("//")) continue;
                int comma = line.IndexOf(',');
                if (comma <= 0) continue;
                _translations[line.Substring(0, comma)] = Unescape(line.Substring(comma + 1));
            }
            Plugin.Log.LogInfo($"Loaded {_translations.Count} static text(s).");
        }

        /// <summary>Reverse of build.py static_line: "text" with "" and \\, \n escapes.</summary>
        private static string Unescape(string field)
        {
            if (field.Length >= 2 && field[0] == '"' && field[field.Length - 1] == '"')
                field = field.Substring(1, field.Length - 2).Replace("\"\"", "\"");
            var sb = new StringBuilder(field.Length);
            for (int i = 0; i < field.Length; i++)
            {
                char c = field[i];
                if (c == '\\' && i + 1 < field.Length)
                {
                    char n = field[++i];
                    sb.Append(n == 'n' ? '\n' : n);
                }
                else sb.Append(c);
            }
            return sb.ToString();
        }

        internal static string Key(string text)
        {
            byte[] hash = Sha1.ComputeHash(Encoding.UTF8.GetBytes(text));
            var sb = new StringBuilder("static.", 17);
            for (int i = 0; i < 5; i++) sb.Append(hash[i].ToString("x2"));
            return sb.ToString();
        }

        /// <summary>True if the game localizes this component itself.</summary>
        private static bool Localized(TMP_Text tmp)
        {
            var loc = tmp.GetComponent<LocalizableTMPText>();
            return loc != null && !loc.ignoreLocalisation;
        }

        /// <summary>Swap the current text to its translation if it is a known static English text.</summary>
        private static void Apply(TMP_Text tmp, bool fromCode)
        {
            string text = tmp.text;
            if (string.IsNullOrEmpty(text)) return;

            if (_english.TryGetValue(tmp, out string english))
            {
                if (text == english || (_translations.TryGetValue(Key(english), out string swapped) && text == swapped))
                    return; // our own text, already handled
                // Code replaced the swapped text: it owns the component now.
                _english.Remove(tmp);
                if (Plugin.LogStaticText.Value)
                    LogOnce("overwritten", Key(english), tmp);
            }

            string key = Key(text);
            if (!_translations.TryGetValue(key, out string translation))
            {
                if (Plugin.LogStaticText.Value && !fromCode && Plugin.IsCurrentLanguage() && !Localized(tmp))
                    LogOnce("untranslated", key, tmp);
                return;
            }
            if (Localized(tmp) || tmp.GetComponentInParent<TMP_InputField>() != null) return;

            _english.Add(tmp, text);
            Write(tmp, translation);
            if (Plugin.LogStaticText.Value) LogOnce("swapped", key, tmp);
        }

        private static void Restore(TMP_Text tmp)
        {
            if (!_english.TryGetValue(tmp, out string english)) return;
            _english.Remove(tmp);
            Write(tmp, english);
        }

        private static void Write(TMP_Text tmp, string text)
        {
            _writing = true;
            try { tmp.text = text; }
            finally { _writing = false; }
        }

        /// <summary>Logs key and object path only, never the text (no spoilers in logs).</summary>
        private static void LogOnce(string what, string key, TMP_Text tmp)
        {
            string path = HierarchyPath(tmp.transform);
            if (Logged.Add(what + key + path))
                Plugin.Log.LogInfo($"Static text {what}: {key} at {tmp.gameObject.scene.name}: {path}");
        }

        private static string HierarchyPath(Transform t) =>
            t.parent == null ? t.name : HierarchyPath(t.parent) + "/" + t.name;

        // Entry points from the patches. They run inside the game's and TMP's own
        // code, so any exception turns the feature off instead of propagating
        // (see Feature). Game members are only touched in the *Impl methods.

        internal static void Refresh()
        {
            if (!Plugin.Static.Enabled) return;
            try { RefreshImpl(); }
            catch (Exception e) { Plugin.Static.Fail(e); }
        }

        internal static void OnEnabled(TMP_Text tmp)
        {
            if (_translations.Count == 0 || !Plugin.Static.Enabled) return;
            try { OnEnabledImpl(tmp); }
            catch (Exception e) { Plugin.Static.Fail(e); }
        }

        internal static void OnSet(TMP_Text tmp)
        {
            if (_writing || !Plugin.Static.Enabled) return;
            try { OnSetImpl(tmp); }
            catch (Exception e) { Plugin.Static.Fail(e); }
        }

        /// <summary>Language changed: swap or restore every TMP text in loaded scenes, active or not.</summary>
        private static void RefreshImpl()
        {
            bool active = Plugin.IsCurrentLanguage();
            int swapped = 0, restored = 0;
            foreach (var tmp in Resources.FindObjectsOfTypeAll<TMP_Text>())
            {
                if (!tmp.gameObject.scene.IsValid()) continue; // prefabs and other assets
                bool had = _english.TryGetValue(tmp, out _);
                if (active)
                {
                    Apply(tmp, fromCode: false);
                    if (!had && _english.TryGetValue(tmp, out _)) swapped++;
                }
                else if (had)
                {
                    Restore(tmp);
                    restored++;
                }
            }
            Plugin.Log.LogInfo($"Static text refresh ({SettingsService.CurrentLanguage}): {swapped} swapped, {restored} restored.");
        }

        private static void OnEnabledImpl(TMP_Text tmp)
        {
            if (Plugin.IsCurrentLanguage()) Apply(tmp, fromCode: false);
        }

        private static void OnSetImpl(TMP_Text tmp)
        {
            if (_translations.Count > 0 && Plugin.IsCurrentLanguage()) Apply(tmp, fromCode: true);
            else _english.Remove(tmp); // code set an English text: nothing to restore
        }
    }

    [HarmonyPatch]
    internal static class StaticTextPatches
    {
        [HarmonyPostfix]
        [HarmonyPatch(typeof(TextMeshProUGUI), "OnEnable")]
        private static void EnableUgui(TextMeshProUGUI __instance) => StaticText.OnEnabled(__instance);

        [HarmonyPostfix]
        [HarmonyPatch(typeof(TextMeshPro), "OnEnable")]
        private static void EnableWorld(TextMeshPro __instance) => StaticText.OnEnabled(__instance);

        [HarmonyPostfix]
        [HarmonyPatch(typeof(TMP_Text), nameof(TMP_Text.text), MethodType.Setter)]
        private static void SetTextProperty(TMP_Text __instance) => StaticText.OnSet(__instance);

        [HarmonyPostfix]
        [HarmonyPatch(typeof(TMP_Text), nameof(TMP_Text.SetText), typeof(string))]
        private static void SetText(TMP_Text __instance) => StaticText.OnSet(__instance);

        [HarmonyPostfix]
        [HarmonyPatch(typeof(TMP_Text), nameof(TMP_Text.SetText), typeof(string), typeof(bool))]
        private static void SetTextSync(TMP_Text __instance) => StaticText.OnSet(__instance);

        [HarmonyPostfix]
        [HarmonyPatch(typeof(LocalizationService), nameof(LocalizationService.LoadLanguage))]
        private static void LanguageLoaded() => StaticText.Refresh();
    }
}
