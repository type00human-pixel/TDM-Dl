# Settings — supported filename tags

This reference describes the implementation in `tdm_dl/helper/path.py` shipped with **0.34.3**. Tags are case-sensitive. Names such as `{ArtistName}`, `{AlbumTitle}`, `{AudioQuality}`, `{Flag}` and `{None}` from other tools are **not** supported aliases. Unknown tags remain unchanged in the template.

## Names and titles

| Tag | Context | Example |
| --- | --- | --- |
| `{artist_name}` | Track / video; artist list, affected by the primary-album-artist setting | The Beatles |
| `{album_artist}` | Media with album-artist information; first album artist | The Beatles |
| `{album_artists}` | Media with album-artist information; joined album artists | Artist A, Artist B |
| `{album_title}` | Album or track | Please Please Me (Remastered) |
| `{track_title}` | Track or video (also used for the video title) | I Saw Her Standing There |
| `{playlist_name}` | Playlist | Favorites |
| `{mix_name}` | Mix | My Daily Mix |

## Numbers and volumes

| Tag | Context | Example |
| --- | --- | --- |
| `{album_track_num}` | Track / video | 01 |
| `{album_num_tracks}` | Track / video album information | 14 |
| `{list_pos}` | Track / video position in playlist or list | 01 |
| `{album_num_volumes}` | Album | 1 |
| `{track_volume_num}` | Track / video | 1 |
| `{track_volume_num_optional}` | Track / video; empty for a single-volume album | 2 |
| `{track_volume_num_optional_CD}` | Track / video; empty for a single-volume album | CD2 |

Number padding follows the minimum track-number padding setting and the total number of items.

## Dates, identifiers and quality

| Tag | Context | Example |
| --- | --- | --- |
| `{album_year}` | Album / track | 1963 |
| `{album_date}` | Album / track | 1963-03-22 |
| `{album_id}` | Album / track | 55163243 |
| `{track_id}` | Track | 55163244 |
| `{playlist_id}` | Playlist | Provider playlist ID |
| `{album_artist_id}` | Album; primary artist ID | Provider artist ID |
| `{track_artist_id}` | Track; primary album artist ID | Provider artist ID |
| `{isrc}` | Track | Provider ISRC |
| `{track_quality}` | Track; joined source metadata tags, not the selected output codec | LOSSLESS |
| `{video_quality}` | Video; source-provided label | Provider video-quality label |
| `{media_type}` | Album / track album type | ALBUM |
| `{track_explicit}` | Track / video; empty for non-explicit content | ` (Explicit)` |
| `{album_explicit}` | Album; empty for non-explicit content | ` (Explicit)` |

There is no combined `M/A/E` flag placeholder. Source metadata and its labels vary; a tag is not a guarantee of the actual downloaded stream quality.

## Duration

| Tag | Context | Example |
| --- | --- | --- |
| `{track_duration_seconds}` | Track / video | 173 |
| `{track_duration_minutes}` | Track / video | 2:53 |
| `{album_duration_seconds}` | Album | 1919 |
| `{album_duration_minutes}` | Album | 31:59 |

These are filename placeholders, separate from duration displayed in the GUI. On-screen totals use hours for long playlists. Filename minute-format tags retain total minutes, and filename sanitization may replace `:` for filesystem compatibility.

The code contains `playlist_duration_*` branches but currently restricts them to Album objects; they are not documented as working playlist placeholders. There are no dedicated `{VideoYear}`, `{VideoNumber}`, `{NumberOfVideos}` or `{None}` equivalents.

## Ready-to-use templates

Track:
```text
Tracks/{artist_name} - {track_title}{track_explicit}
```

Album tracks:
```text
Albums/{album_artist}/{album_title}/{album_track_num}. {track_title}
```

Playlist tracks:
```text
Playlists/{playlist_name}/{list_pos}. {artist_name} - {track_title}
```

Video:
```text
Videos/{artist_name} - {track_title}{track_explicit}
```

Available fields depend on the media object at the point a template is expanded. A listed tag may remain unchanged if the relevant metadata is unavailable or the context does not match.
