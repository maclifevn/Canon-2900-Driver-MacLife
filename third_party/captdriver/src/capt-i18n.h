/*
 * User-facing message language for the Canon LBP2900 macOS package.
 *
 * Licensed under the GNU General Public License Version 3 or later.
 *
 * The installer writes "vi" or "en" to CAPT_LANGUAGE_FILE. CAPT_LANG in the
 * environment overrides it (tests); without either, the CUPS job LANG decides.
 * Only the text after ERROR:/INFO: is translated; DEBUG lines keep the
 * technical details in English for diagnosis.
 */
#pragma once

#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CAPT_LANGUAGE_FILE "/Library/Application Support/Canon LBP2900 OpenCAPT/language"

static inline bool capt_lang_is_vi(const char *value)
{
	return value && (value[0] == 'v' || value[0] == 'V') && (value[1] == 'i' || value[1] == 'I');
}

static inline bool capt_lang_vi(void)
{
	static int cached = -1;
	if (cached >= 0)
		return cached;

	const char *forced = getenv("CAPT_LANG");
	if (forced && *forced)
		return (cached = capt_lang_is_vi(forced));

	char value[8] = "";
	FILE *f = fopen(CAPT_LANGUAGE_FILE, "r");
	if (f) {
		bool ok = fgets(value, sizeof(value), f) != NULL;
		fclose(f);
		if (ok && value[0] != '\0' && value[0] != '\n')
			return (cached = capt_lang_is_vi(value));
	}
	return (cached = capt_lang_is_vi(getenv("LANG")));
}

/* Pick the English or Vietnamese text; both must take the same printf arguments. */
#define TR(en, vi) (capt_lang_vi() ? (vi) : (en))

/* Messages shared by the filter and the USB backend. */
#define CAPT_MSG_LOST TR( \
	"Lost connection to the printer. Check the USB cable and that the printer is on, then print again.", \
	"Mất kết nối với máy in. Kiểm tra dây USB và nguồn máy in, rồi in lại.")
#define CAPT_MSG_NO_RESPONSE TR( \
	"The printer is not responding. Turn it off for 10 seconds, turn it on again, then print again.", \
	"Máy in không phản hồi. Tắt máy in khoảng 10 giây, bật lại rồi in lại.")
#define CAPT_MSG_BAD_DATA TR( \
	"The print data is damaged. Print the document again.", \
	"Dữ liệu in bị lỗi. Hãy in lại tài liệu.")
