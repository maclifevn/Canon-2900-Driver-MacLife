/*
 * Copyright (C) 2013 Alexey Galakhov <agalakhov@gmail.com>
 *
 * Licensed under the GNU General Public License Version 3
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program. If not, see <http://www.gnu.org/licenses/>.
 */

#include "paper.h"
#include <cups/raster.h>
#include <stdio.h>
#include <string.h>

/*
 * The page size the printer is told, which it takes as the size of the paper
 * in its tray. Upstream copied MediaType here, which holds the media type
 * ("Plain"), so every page was announced as A4: an A5 or Letter page then
 * printed against the A4 edge. Match the page dimensions instead (PPD sizes,
 * in points); they do not depend on how the client named the size.
 */
static const struct {
	const char *name;
	float width, height;
} known_sizes[] = {
	{ "A4", 595, 842 }, { "A5", 420, 595 }, { "B5", 516, 729 },
	{ "Executive", 522, 756 }, { "Legal", 612, 1008 }, { "Letter", 612, 792 },
	{ "PRC16K", 414, 610 }, { "Env10", 297, 684 }, { "EnvC5", 459, 649 },
	{ "EnvDL", 312, 624 }, { "EnvMonarch", 279, 540 },
};

static const char *page_size_name(const struct cups_page_header2_s *header)
{
	float width = header->cupsPageSize[0], height = header->cupsPageSize[1];
	for (size_t i = 0; i < sizeof(known_sizes) / sizeof(known_sizes[0]); i++) {
		float dw = width - known_sizes[i].width, dh = height - known_sizes[i].height;
		if (dw > -2 && dw < 2 && dh > -2 && dh < 2)
			return known_sizes[i].name;
	}
	return header->cupsPageSizeName; /* other sizes: the printer default (A4) */
}

void page_set_dims(struct page_dims_s *dims, const struct cups_page_header2_s *header)
{
	dims->media_type = header->cupsMediaType;
	strncpy(dims->media_size, page_size_name(header), sizeof(dims->media_size) - 1);
	dims->media_size[sizeof(dims->media_size) - 1] = '\0';
	dims->paper_width  = header->cupsPageSize[0] * header->HWResolution[0] / 72.0f;
	dims->paper_height = header->cupsPageSize[1] * header->HWResolution[1] / 72.0f;
	dims->toner_save = header->cupsInteger[0];
	dims->ink_k = header->cupsInteger[1];
	dims->manual_duplex = header->cupsInteger[2];
	dims->line_size = header->cupsBytesPerLine;
	dims->num_lines = header->cupsHeight;
	dims->band_size = header->cupsRowCount;
	dims->margin_height = (header->cupsPageSize[1] - header->cupsImagingBBox[3]) / 72.0f * header->HWResolution[1];
	dims->margin_width = header->cupsImagingBBox[0] / 72.0f * header->HWResolution[0];

	if (header->HWResolution[1] == 400)
	  dims->media_adapt  = 0x81;
	else
	  dims->media_adapt  = 0x11;
}
