using System.Globalization;
using System.Text;
using Jellyfin.Data.Enums;
using Jellyfin.Database.Implementations.Enums;
using MediaBrowser.Controller.Entities;
using MediaBrowser.Controller.Library;
using MediaBrowser.Model.Querying;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Logging;

namespace Jellyfin.Plugin.Jellify.Api;

/// <summary>One letter of the index: where its items start in the sorted list, and how many there are.</summary>
public record LetterEntry(string Letter, int StartIndex, int Count);

/// <summary>The A to Z index of one sorted list.</summary>
public record LetterIndex(int TotalRecordCount, string SortBy, IReadOnlyList<LetterEntry> Letters);

/// <summary>
/// Gives clients the position of each letter in a sorted library list, so an A to Z bar can jump
/// with one request: GET /Items?startIndex={StartIndex} with the same filters and sort.
/// </summary>
[ApiController]
[Authorize]
[Route("Jellify")]
public class LetterIndexController : ControllerBase
{
    private readonly ILibraryManager _libraryManager;
    private readonly IUserManager _userManager;
    private readonly ILogger<LetterIndexController> _logger;

    public LetterIndexController(ILibraryManager libraryManager, IUserManager userManager, ILogger<LetterIndexController> logger)
    {
        _libraryManager = libraryManager;
        _userManager = userManager;
        _logger = logger;
    }

    /// <summary>
    /// Letters of the list that GET /Items (or /Artists/AlbumArtists for MusicArtist) returns for the same
    /// userId, parentId, includeItemTypes, sortBy=Name|SortName, sortOrder=Ascending and isFavorite.
    /// </summary>
    [HttpGet("LetterIndex")]
    [ProducesResponseType(StatusCodes.Status200OK)]
    public ActionResult<LetterIndex> GetLetterIndex(
        [FromQuery] Guid userId,
        [FromQuery] Guid? parentId,
        [FromQuery] BaseItemKind includeItemTypes = BaseItemKind.Audio,
        [FromQuery] ItemSortBy sortBy = ItemSortBy.SortName,
        [FromQuery] bool? isFavorite = null)
    {
        if (sortBy != ItemSortBy.Name && sortBy != ItemSortBy.SortName)
        {
            return BadRequest("sortBy must be Name or SortName");
        }

        var user = _userManager.GetUserById(userId);
        if (user is null)
        {
            return NotFound("Unknown user");
        }

        var query = new InternalItemsQuery(user)
        {
            Recursive = true,
            IsFavorite = isFavorite,
            OrderBy = [(sortBy, SortOrder.Ascending)],
        };

        IReadOnlyList<BaseItem> items;
        if (includeItemTypes == BaseItemKind.MusicArtist)
        {
            // Same list as /Artists/AlbumArtists: artists with albums in the library.
            if (parentId.HasValue)
            {
                query.AncestorIds = [parentId.Value];
            }

            items = _libraryManager.GetAlbumArtists(query).Items.Select(i => i.Item).ToList();
        }
        else
        {
            query.IncludeItemTypes = [includeItemTypes];
            var folder = parentId.HasValue
                ? _libraryManager.GetItemById(parentId.Value) as Folder
                : _libraryManager.GetUserRootFolder();
            if (folder is null)
            {
                return NotFound("Unknown parentId");
            }

            items = folder.GetItems(query).Items;
        }

        var letters = new List<LetterEntry>();
        var seen = new Dictionary<string, int>();
        for (var i = 0; i < items.Count; i++)
        {
            var item = items[i];
            var key = sortBy == ItemSortBy.Name ? item.Name : item.SortName;
            var letter = LetterOf(key);
            if (seen.TryGetValue(letter, out var at))
            {
                letters[at] = letters[at] with { Count = letters[at].Count + 1 };
            }
            else
            {
                seen[letter] = letters.Count;
                letters.Add(new LetterEntry(letter, i, 1));
            }
        }

        _logger.LogInformation(
            "Letter index of {Count} {Kind} by {SortBy}: {Letters} letters",
            items.Count,
            includeItemTypes,
            sortBy,
            letters.Count);
        return new LetterIndex(items.Count, sortBy.ToString(), letters);
    }

    /// <summary>A to Z for names that start with a letter, accents removed (À is A); # for everything else.</summary>
    internal static string LetterOf(string? name)
    {
        var trimmed = name?.TrimStart();
        if (string.IsNullOrEmpty(trimmed))
        {
            return "#";
        }

        var first = trimmed[..(char.IsSurrogatePair(trimmed, 0) ? 2 : 1)].Normalize(NormalizationForm.FormD);
        var c = char.ToUpperInvariant(first[0]);
        return c is >= 'A' and <= 'Z' && CharUnicodeInfo.GetUnicodeCategory(c) == UnicodeCategory.UppercaseLetter
            ? c.ToString()
            : "#";
    }
}
