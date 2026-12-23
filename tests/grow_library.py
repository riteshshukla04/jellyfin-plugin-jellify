"""Adds generated albums to a test music folder so the library has a few thousand tracks.

Every track is a copy of one 2 s silent MP3 with its own tags, so the files stay small.
Titles are two words drawn with a fixed seed from word lists that cover the alphabet the
way English titles do (many S, T and C titles, few X and Z), plus some digits and accents.

Usage: python3 -I grow_library.py <music dir> <ffmpeg> [albums]   (default 335 albums of 10 tracks)
"""

import concurrent.futures
import os
import random
import subprocess
import sys

FIRST = ("Amber Ashen Bitter Blue Broken Burning Cold Crimson Crystal Dark Distant Drifting Electric Empty "
         "Endless Faded Falling Fading Final Frozen Gentle Golden Hollow Holy Hidden Iron Ivory Jagged Kind "
         "Last Late Little Lonely Lost Lucky Midnight Modern Neon Northern Old Open Pale Paper Quiet Quick Rainy "
         "Red Restless Rising Rusty Sacred Salt Secret Shallow Silent Silver Slow Small Soft Southern Static "
         "Still Strange Summer Sweet The The The The Tiny Twin Under Velvet Violet Wild Winter Wooden Young "
         "Zero Yellow Xenon Ünder Éternal 1999 24").split()
SECOND = ("Afternoon Angels Avenue Ballad Bells Birds Blues Bridge Canyon Circles City Clouds Coast Dancer "
          "Dawn Days Dreams Echoes Engines Fields Fire Flowers Garden Ghosts Glass Harbor Hearts Highway "
          "Horizon Island Lanterns Letters Light Lines Machines Memory Moon Morning Mountain Night Ocean "
          "Party Rain River Road Roses Season Shadows Signals Skyline Smoke Song Stars Station Storm Streets "
          "Summer Sun Thunder Tides Towers Train Valley Voices Waves Window Wings Winter Youth").split()
ARTISTS = ("Ada Lowe|Basil Crane|Cora Vance|Dmitri Hale|Esme Rook|Felix Moor|Greta Lind|Hugo Pell|Iris Kade|"
           "Jonah Wilde|Kira Stone|Leo Marsh|Mina Roth|Nils Archer|Opal Grey|Pia Holt|Quinn Avery|Rhea Fox|"
           "Silas Penn|Tess Lyle|Uma Black|Viggo Lark|Wren Hayes|Xavi Lomas|Yara Bell|Zane Cole|Söl Øster|"
           "The Paper Kites Club|The Night Shift|Static Bloom").split("|")


def main():
    music, ffmpeg = sys.argv[1], sys.argv[2]
    albums = int(sys.argv[3]) if len(sys.argv) > 3 else 335
    rng = random.Random(20261223)
    root = os.path.join(music, "zz-bulk")
    os.makedirs(root, exist_ok=True)
    base = os.path.join(root, ".silence.mp3")
    if not os.path.exists(base):
        subprocess.run([ffmpeg, "-nostdin", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "anullsrc=r=22050:cl=mono", "-t", "2", "-b:a", "32k", base], check=True)
    jobs = []
    for a in range(albums):
        artist = ARTISTS[a % len(ARTISTS)]
        album = f"{rng.choice(FIRST)} {rng.choice(SECOND)} Vol. {a + 1}"
        folder = os.path.join(root, f"{a + 1:03d} {album}")
        os.makedirs(folder, exist_ok=True)
        for t in range(10):
            title = f"{rng.choice(FIRST)} {rng.choice(SECOND)}"
            path = os.path.join(folder, f"{t + 1:02d} {title}.mp3")
            if not os.path.exists(path):
                jobs.append([ffmpeg, "-nostdin", "-y", "-loglevel", "error", "-i", base, "-c", "copy",
                             "-metadata", f"title={title}", "-metadata", f"artist={artist}",
                             "-metadata", f"album_artist={artist}", "-metadata", f"album={album}",
                             "-metadata", f"track={t + 1}", "-metadata", "genre=Bulk", path])
    with concurrent.futures.ThreadPoolExecutor(8) as pool:
        for r in pool.map(lambda j: subprocess.run(j, capture_output=True), jobs):
            if r.returncode:
                raise SystemExit(r.stderr.decode())
    print(f"{albums} albums, {albums * 10} tracks in {root} ({len(jobs)} written now)")


if __name__ == "__main__":
    main()
