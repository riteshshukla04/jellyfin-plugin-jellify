# Jellify plugin for Jellyfin

Server endpoints for the [Jellify](https://github.com/Jellify-Music/App) music client. The first one is an A to Z index, so the Library's alphabet bar can jump straight to a letter instead of paging through the list.

## Why

Jellify's alphabet bar loads 400 items at a time until the tapped letter shows up. On a large library that means many requests before anything scrolls. The stock API has `nameStartsWith` and `nameLessThan`, but they compare against `SortName`, and a track's `SortName` starts with its disc and track numbers (`0001 - 0001 - Title`), so they find nothing for tracks.

## `GET /Jellify/LetterIndex`

Requires a signed-in user (any `Authorization: MediaBrowser ... Token="..."` header the server accepts).

| Query parameter    | Default    | Meaning                                                                                    |
| ------------------ | ---------- | ------------------------------------------------------------------------------------------ |
| `userId`           | required   | The user whose library view is indexed                                                     |
| `parentId`         | none       | A library. Without it, every library the user can see, like `/Items` without `parentId`    |
| `includeItemTypes` | `Audio`    | `Audio`, `MusicAlbum`, or `MusicArtist` (the `/Artists/AlbumArtists` list)                 |
| `sortBy`           | `SortName` | `Name` or `SortName`, ascending. Jellify sorts tracks by `Name`                            |
| `isFavorite`       | none       | Same filter as `/Items`                                                                    |

```json
{
  "TotalRecordCount": 4000,
  "SortBy": "Name",
  "Letters": [
    { "Letter": "#", "StartIndex": 0, "Count": 77 },
    { "Letter": "A", "StartIndex": 77, "Count": 88 },
    { "Letter": "S", "StartIndex": 2415, "Count": 640 }
  ]
}
```

`StartIndex` is the position of the letter's first item in the list that `/Items` returns with the same parameters, so a client jumps with one request: `/Items?...&startIndex={StartIndex}`. Letters are A to Z with accents removed (`À` counts as `A`). Anything else is `#`.

## Build and install

The project compiles against the assemblies of an installed Jellyfin server, so it needs no NuGet packages besides the .NET SDK. It targets Jellyfin 12.4 (.NET 10).

```sh
dotnet build src/Jellyfin.Plugin.Jellify -c Release -p:JellyfinDir=/Applications/Jellyfin.app/Contents/MacOS
mkdir -p "<jellyfin data dir>/plugins/Jellify_0.1.0.0"
cp src/Jellyfin.Plugin.Jellify/bin/Release/net10.0/Jellyfin.Plugin.Jellify.dll meta.json "<jellyfin data dir>/plugins/Jellify_0.1.0.0/"
```

Restart the server. Its log then shows `Loaded plugin: "Jellify" "0.1.0.0"`.

## Tests

- `tests/verify_letter_index.py [server] [user]` signs in, fetches the full sorted lists with the stock API and checks every letter of the index: the start index, the count, and that `/Items?startIndex=` lands on that letter. It covers tracks by `Name` (with and without `parentId`), albums and album artists.
- `tests/grow_library.py <music dir> <ffmpeg> [albums]` adds generated albums of small silent MP3s to a test library, to try a few thousand tracks.

Checked on Jellyfin 12.4 with Jellify's fixture library grown to 4,000 tracks: all four lists match, and the index takes 60 to 160 ms.

## Known limits

- The index is built from the full item list in memory. That is fine for thousands of items; a very large library would want a database query that reads only names.
- Any signed-in user can pass another `userId`. Only letters and counts come back, but the endpoint should use the caller's own user unless the caller is an administrator, as `/Items` does.
