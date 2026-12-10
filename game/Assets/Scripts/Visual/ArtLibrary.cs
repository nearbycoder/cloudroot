using System;
using System.Collections.Generic;
using UnityEngine;

namespace Cloudroot
{
    /// <summary>Asset references collected by the editor (Cloudroot ▸ Setup Project).</summary>
    public class ArtLibrary : ScriptableObject
    {
        [Serializable] public class ClipEntry { public string name; public AudioClip clip; }

        public List<ClipEntry> clips = new List<ClipEntry>();
        public Material sprite, spriteAdd, spriteBG, ground, ghostIsland, islandShadow, skySea, particle, particleAdd;
        public Texture2D paperGrain;
        public Font font, fontBold;
        public UnityEngine.Rendering.VolumeProfile volume;
    }
}
