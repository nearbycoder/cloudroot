using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.TestTools;
using UnityEngine.UIElements;

namespace Cloudroot.Tests
{
    public class ControllerTests : InputTestFixture
    {
        Game g;
        Gamepad pad;
        string originalSlot;
        VisualElement Focus => g.ui.root.Q(className: "pad-focus");
        string Panel => g.ui.root.Q<Label>(className: "panel-title")?.text;

        public override void Setup()
        {
            base.Setup();
            originalSlot = SaveSystem.Slot;
            SaveSystem.Slot = "controller-test-" + System.Guid.NewGuid().ToString("N");
            pad = InputSystem.AddDevice<Gamepad>();
            g = Game.I != null ? Game.I : new GameObject("Game").AddComponent<Game>();
            g.StartTitle();
        }

        public override void TearDown()
        {
            g.StartTitle();
            SaveSystem.Delete();
            SaveSystem.Slot = originalSlot;
            base.TearDown();
        }

        IEnumerator Tap(ButtonControl button)
        {
            Press(button, queueEventOnly: true);
            yield return null;
            Release(button, queueEventOnly: true);
            yield return null;
        }

        [UnityTest]
        public IEnumerator TitleSettingsPauseAndSaveConfirmation()
        {
            yield return null;
            yield return null;
            Assert.IsNull(Keyboard.current);
            Assert.AreEqual("New Game", (Focus as Button)?.text);
            Assert.IsNotNull(g.ui.root.Q("pad-A"));
            yield return Tap(pad.dpad.down);
            Assert.AreEqual("Settings", (Focus as Button)?.text);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual("Settings", Panel);
            Assert.AreEqual("-", (Focus as Button)?.text);
            yield return Tap(pad.dpad.right);
            Assert.AreEqual("+", (Focus as Button)?.text);
            yield return Tap(pad.buttonEast);
            Assert.IsNull(Panel);
            Assert.AreEqual("Settings", (Focus as Button)?.text);
            yield return Tap(pad.dpad.up);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual(GameState.Playing, g.state);
            Assert.IsTrue(SaveSystem.Exists());
            Assert.IsNotNull(g.ui.root.Q("pad-X"));
            yield return Tap(pad.startButton);
            Assert.AreEqual("Resume", (Focus as Button)?.text);
            Set(pad.leftStick, Vector2.down, queueEventOnly: true);
            yield return null;
            Set(pad.leftStick, Vector2.zero, queueEventOnly: true);
            yield return null;
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual("Settings", Panel);
            Assert.AreEqual(GameState.Paused, g.state);
            yield return Tap(pad.buttonEast);
            Assert.AreEqual("Paused", Panel);
            yield return Tap(pad.dpad.down);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual(GameState.Title, g.state);
            yield return Tap(pad.dpad.down);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual("Cancel", (Focus as Button)?.text);
            yield return Tap(pad.buttonEast);
            Assert.AreEqual("Continue", (Focus as Button)?.text);
            Assert.IsTrue(SaveSystem.Exists());
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual(GameState.Playing, g.state);
        }

        [UnityTest]
        public IEnumerator PromptsFollowTheCurrentDevice()
        {
            yield return null;
            Assert.IsNotNull(g.ui.root.Q("pad-A"));
            var sony = InputSystem.AddDevice<UnityEngine.InputSystem.DualShock.DualShockGamepad>();
            yield return null;
            Assert.IsNotNull(g.ui.root.Q("pad-Cross"));
            Assert.IsNull(g.ui.root.Q("pad-A"));
            g.NewGame(42);
            yield return null;
            Assert.IsNotNull(g.ui.root.Q("pad-Square"));
            var keyboard = InputSystem.AddDevice<Keyboard>();
            yield return Tap(keyboard.bKey);
            Assert.AreEqual("Build", Panel);
            Assert.IsFalse(g.ui.UsingGamepad);
            Assert.IsNull(Focus);
            yield return Tap(sony.buttonEast);
            Assert.IsNull(Panel);
            Assert.IsTrue(g.ui.UsingGamepad);
            InputSystem.RemoveDevice(sony);
            InputSystem.RemoveDevice(pad);
            yield return null;
            Assert.IsFalse(g.ui.UsingGamepad);
            Assert.IsNull(g.ui.root.Q(className: "pad-icon"));
        }

        [UnityTest]
        public IEnumerator GameplayShortcutsAndRebuiltMenus()
        {
            g.NewGame(42);
            yield return null;
            Press(pad.buttonWest, queueEventOnly: true);
            yield return null;
            Assert.IsTrue(g.player.last.actionPressed);
            yield return null;
            Assert.IsTrue(g.player.last.action);
            Assert.IsFalse(g.player.last.interact);
            Release(pad.buttonWest, queueEventOnly: true);
            yield return null;
            g.prog.skillPoints = 1;
            yield return Tap(pad.dpad.up);
            Assert.AreEqual("Skills", Panel);
            yield return Tap(pad.dpad.right);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual("Learn", (Focus as Button)?.text);
            yield return Tap(pad.buttonSouth);
            Assert.IsTrue(g.prog.Has("smithing"));
            Assert.IsTrue(Focus.ClassListContains("selected"));
            yield return Tap(pad.buttonEast);
            Assert.IsFalse(g.player.last.dash);
            yield return Tap(pad.dpad.down);
            Assert.AreEqual("Bag", Panel);
            yield return Tap(pad.dpad.right);
            yield return Tap(pad.buttonSouth);
            Assert.IsTrue(Focus.ClassListContains("active"));
            Assert.AreEqual("Feats", (Focus as Button)?.text);
            yield return Tap(pad.buttonEast);
            yield return Tap(pad.selectButton);
            Assert.AreEqual("Sky Map", Panel);
            yield return Tap(pad.buttonEast);
            g.inv.Add("glim", 100);
            yield return Tap(pad.dpad.right);
            Assert.AreEqual("Sky Map", Panel);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual(1, g.islandsBought);
            Assert.IsFalse(g.ui.PanelOpen);
            g.state = GameState.Victory;
            g.ui.ShowVictory();
            yield return Tap(pad.buttonEast);
            Assert.AreEqual(GameState.Playing, g.state);
            g.QuitToTitle(); // the island animation must not outlive the world
            yield return null;
            yield return null;
        }

        Vector2Int FreeBuildingSite()
        {
            for (int x = 0; x < World.GridN; x++)
                for (int z = 0; z < World.GridN; z++)
                    if (g.world.CanPlace(x, z, 2, out _)) return new Vector2Int(x, z);
            throw new AssertionException("No free building site");
        }

        [UnityTest]
        public IEnumerator MarketScrollsToSelectionAndRecoversAfterSale()
        {
            g.NewGame(123);
            g.prog.Grant("trading");
            foreach (var id in Db.ItemOrder) g.inv.Add(id, 50);
            var market = g.PlaceStructure(Db.Structures["market"], FreeBuildingSite());
            yield return null;
            g.ui.OpenStructure(market);
            yield return null;
            yield return null;
            Assert.AreEqual("Market", Panel);
            for (int i = 0; i < 9; i++) yield return Tap(pad.dpad.down);
            yield return null;
            var scroll = g.ui.root.Q<ScrollView>();
            Assert.Greater(scroll.scrollOffset.y, 0);
            Assert.IsTrue(scroll.contentViewport.worldBound.Contains(Focus.worldBound.center));
            Assert.AreEqual("1", (Focus as Button)?.text);
            yield return Tap(pad.dpad.right);
            Assert.AreEqual("All", (Focus as Button)?.text);
            int glims = g.inv.Get("glim");
            yield return Tap(pad.buttonSouth);
            yield return null;
            Assert.Greater(g.inv.Get("glim"), glims);
            Assert.IsTrue(g.ui.root.Q<ScrollView>().contentViewport.worldBound.Contains(Focus.worldBound.center));
        }

        [UnityTest]
        public IEnumerator BuildPlacementAndCraftingUseSeparatePresses()
        {
            g.NewGame(123);
            g.inv.Add("wood", 20);
            g.inv.Add("stone", 20);
            yield return null;
            yield return Tap(pad.dpad.left);
            Assert.AreEqual("Build", Panel);
            yield return Tap(pad.buttonSouth);
            Assert.IsTrue(g.ui.IsPlacing);
            yield return Tap(pad.buttonEast);
            Assert.IsFalse(g.ui.IsPlacing);
            Assert.AreEqual(0, g.world.structures.Count);
            var tile = FreeBuildingSite();
            g.player.Teleport(World.TileCenter(tile) + new Vector3(0.5f, 0, 2.7f));
            g.player.facing = Vector3.back;
            yield return Tap(pad.dpad.left);
            yield return Tap(pad.buttonSouth);
            Assert.IsTrue(g.ui.IsPlacing);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual("Kiln", Panel);
            Assert.AreEqual(0, g.world.structures[0].queue.Count);
            yield return Tap(pad.buttonEast);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual("Kiln", Panel);
            Assert.AreEqual(0, g.world.structures[0].queue.Count);
            yield return Tap(pad.buttonSouth);
            Assert.AreEqual(1, g.world.structures[0].queue.Count);
        }
    }
}
