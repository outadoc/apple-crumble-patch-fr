using System;
using HarmonyLib;

namespace AppleCrumbleTranslation
{
    /// <summary>
    /// A group of patches that can fail on its own. A game update that renames
    /// something one feature relies on turns that feature off (with an error
    /// in the log) instead of breaking the others or the game.
    ///
    /// Hooks must not touch game members directly: they call
    /// <see cref="Run"/> (or try/catch + <see cref="Fail"/>) around a separate
    /// method, so a MissingFieldException / MissingMethodException thrown when
    /// that method is compiled is caught here.
    /// </summary>
    internal sealed class Feature
    {
        public readonly string Name;
        public bool Enabled { get; private set; } = true;

        public Feature(string name) { Name = name; }

        /// <summary>Apply each patch class; stop and disable the feature at the first failure.</summary>
        public void Patch(Harmony harmony, params Type[] patchClasses)
        {
            foreach (var type in patchClasses)
            {
                if (!Enabled) return;
                try { harmony.CreateClassProcessor(type).Patch(); }
                catch (Exception e) { Fail(e, $"patching {type.Name}"); }
            }
            if (Enabled) Plugin.Log.LogInfo($"{Name}: patched.");
        }

        public void Run(Action action)
        {
            if (!Enabled) return;
            try { action(); }
            catch (Exception e) { Fail(e); }
        }

        /// <summary>
        /// Turn the feature off. Patches already applied stay in place but
        /// their hooks return immediately.
        /// </summary>
        public void Fail(Exception e, string where = "runtime error")
        {
            if (!Enabled) return;
            Enabled = false;
            Plugin.Log.LogError($"{Name} disabled ({where}). The game may have changed in an update. {e}");
        }
    }
}
