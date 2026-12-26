# When something is wrong

First: `./milaan.sh check`. It looks at everything Milaan needs and says what to do.

| What you see | Why | What to do |
|---|---|---|
| **Setup: "Docker can't use the card yet"** | the NVIDIA Container Toolkit is missing | [install it](https://docs.nvidia.com/datacenter/cloud-native/container-toolkit/latest/install-guide.html), then `sudo nvidia-ctk runtime configure --runtime=docker && sudo systemctl restart docker` |
| **Setup: "Something else already uses port 8080"** | another program | `./milaan.sh setup --port 8090` |
| **Setup breaks off during the download** | the network | run it again. What arrived is kept |
| **"Hugging Face does not let you in yet"** | that model has terms of its own | open the page that is named, accept the terms, run again with `HF_TOKEN=hf_...` |
| **The reader does not start: "No available memory for the cache blocks"** | something else is on the card, or the share is too small | `nvidia-smi` shows who uses the card. Then a slightly larger `PATRAM_SHARE` in `.env` |
| **The reader does not start: "out of memory"** | the share is too large, the small models no longer fit | a smaller `PATRAM_SHARE`, or `./milaan.sh setup --size 4bit` |
| **Pages wait and nothing happens** | the reader is still loading (two to five minutes after a start), or has stopped | `./milaan.sh status`, then `./milaan.sh logs patram` |
| **"Milaan is starting again"** | the programs restart after an update or a change of the reader's size | wait a minute and press the button again. Nothing was saved twice |
| **"This copy can't read new papers"** | it runs without a graphics card (`./milaan.sh try`) | open a sample, or install it on a machine with a card |
| **A page was refused as too small** | the figures have fewer dots than can be read | photograph it again, closer. One sheet to a photo |
| **A page is taken for the wrong paper** | an unusual form | open the page and choose the right one. The bill is worked out again at once |
| **Many questions on one bill** | pages without printed lines, faint copies, or a paper that is missing | answer from the top: the first ones move the most money. "Waiting for a paper" can't be answered; add the paper |
| **"Somebody changed this line meanwhile"** | two people work on the same bill | look at the line again, then decide |
| **"Too many wrong passwords"** | a brake against guessing | wait some minutes, or let an administrator give a new first password |
| **The only administrator can't sign in** | | `./milaan.sh password NAME` on the machine |
| **The disk gets full** | papers, old readers, backups | under **Settings, This machine** you see what takes the room. `weights/kept-*` are readers of another size and can be deleted |
| **`verify` says the history is not whole** | the database was changed from outside, or an old copy was put back without its seals | stop using it, keep the machine as it is, compare with a backup |

Still stuck? Open an issue with what `./milaan.sh check` says. Leave out names, amounts and pictures of papers.
