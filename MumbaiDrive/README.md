# Kaali Peeli — Mumbai at dusk

![Game capture](MumbaiDrive.jpg)

Open **index.html** with the assets folder alongside it in a modern desktop browser with WebGL 2. The drive works offline. Run `python src/build.py` to package everything as a standalone MumbaiDrive.html. The earlier arcade game lives in KaaliPeeli.html.

Press Space to cruise, W/S to change speed, A/D to request a turn, M for location search, C to switch cameras, G to fly or land, Q/E for altitude, H for horn and F for photo mode. Select Sound to hear the original loop.

## Geography

The regional snapshot contains 128,330 building footprints, 71,660 road and rail records and 27,746 named place records. Coverage varies. Vehicles follow approximate mapped alignments and can clip through one another. Most heights, façades, traffic, bridge structures, crowd movement and sounds are simulated. This is an original prototype, unsuitable for navigation.

© [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) via [Geofabrik Western Zone](https://download.geofabrik.de/asia/india/western-zone.html). The adapted database is available under [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Choose Map → Map data → Export to retrieve the JSON with its schema. Map chunks encode successive parts of one base64 gzip stream. Source scripts in src use osmium and Shapely to extract geometry from mumbai.osm.pbf and convert it to local metres. Sky from [Poly Haven](https://polyhaven.com/a/qwantani_dusk_2_puresky) under CC0. Three.js includes its MIT license. Afterglow is the original instrumental and procedural animation.

## Overnight media generation

Use only within an authorized Slurm allocation. Review MumbaiNight.txt, then run `MINUTES=240 bash MumbaiNight.txt` at the Linux login prompt. Use 15–480 minutes within your approved limit. Requests one RTX 5000 Ada, six CPUs and 64 GiB host RAM. This is inference and rendering. It will not train a model or alter the game.

The script checks for another KPnight job under the same account, creates a private directory under ~/AI, verifies the embedded scripts and submits one bounded job. Save the printed job ID and path. The cluster needs the Standard partition, rtx5000ada resource and /home/apps/miniconda3/envs/{transformers,vllm} Python runtimes. Use accredited model copies in ~/AI/models/{Qwen36-35B,FLUX-Klein-4B,ACE-Step-Music,Wan22-5B}. The three media models need Diffusers directory layouts. Local imports are probed. If needed, the job tries a wheel-only PyPI installation into a private environment with the shared Transformers packages visible. Set MEDIA_SETUP=0 to skip this. No model downloads or automatic publishing. Some pipelines may be unavailable or exceed memory.

Check REPORT.txt and each stage log. The gallery index.html and manifest.json list available outputs. The procedural coast clip is a fallback. A trailer needs at least one completed Wan shot and audio. Partial outputs stay on disk. Use squeue -j JOBID to monitor or scancel JOBID to stop. Rebuild the pasteable launcher with python night/package.py.

The tools folder includes the earlier scripts and interactive chat and media utilities. ShavakChat prompts for the SSH host and uses normal authentication. Keep credentials, institutional data and model weights outside Git.
