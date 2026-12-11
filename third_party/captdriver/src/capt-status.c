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

#include "capt-status.h"

#include "std.h"
#include "capt-i18n.h"
#include "word.h"
#include "capt-command.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static struct capt_status_s status;
static void track_sheets(uint16_t printed);

static inline char bit(enum capt_flags flag)
{
	return FLAG(&status, flag) ? '1' : '0';
}

#ifdef DEBUG
static void print_status(void)
{
	fprintf(stderr, "DEBUG: CAPT: printer status P1=%c P2=%c B=%c B0=%c B1=%c nE=%c\n",
		bit(CAPT_FL_NOTREADY), bit(CAPT_FL_NOPAPER2),
		bit(CAPT_FL_BUTTON_ON),
		bit(CAPT_FL_BUTTON), bit(CAPT_FL_BUTTON1),
		bit(CAPT_FL_nERROR)
	);
	fprintf(stderr, "DEBUG: CAPT: pages %u/%u/%u/%u\n",
		status.page_decoding,
		status.page_printing,
		status.page_out,
		status.page_completed
	);
}
#endif

static void decode_status(const uint8_t *s, size_t size)
{
	status.status[0] = WORD(s[0], s[1]);

	if (size >= 6)
		status.buf_level = s[CAPT_BSTAT_BUF_LO];
	if (size >= 10)
		status.status[1] = WORD(s[8], s[9]);
	if (size < 22)
		return;

	status.aux            = s[CAPT_XSTAT_AUX];    /* byte 9:  Aux auxiliary engine status */
	status.xstat_cnt      = s[CAPT_XSTAT_CNT];    /* byte 10: Cnt engine flags */
	status.xstat_pap      = s[CAPT_XSTAT_PAP];    /* byte 11: Pap paper availability */
	status.xstat_eng      = WORD(s[CAPT_XSTAT_ENG_LO], s[CAPT_XSTAT_ENG_HI]); /* bytes 13-14: Eng engine error flags */

	status.status[2] = WORD(s[10], s[11]);
	status.status[3] = WORD(s[12], s[13]);

	status.page_decoding  = WORD(s[14], s[15]);
	status.page_printing  = WORD(s[16], s[17]);
	status.page_out       = WORD(s[18], s[19]);
	status.page_completed = WORD(s[20], s[21]);
	status.page_received  = WORD(s[34], s[35]);

	status.status[4] = WORD(s[24], s[25]);

	status.status[5] = WORD(s[30], s[31]);

	status.status[6] = WORD(s[38], s[39]);

	/* Log the page counters and paper-delivery flag whenever they change, to
	 * learn when each sheet leaves the printer (CUPS timestamps each line). */
	static uint16_t logged[4] = { 0xffff, 0xffff, 0xffff, 0xffff };
	static int logged_aux = -1;
	uint16_t now[4] = { status.page_decoding, status.page_printing,
		status.page_out, status.page_completed };
	if (memcmp(now, logged, sizeof(now)) || logged_aux != status.aux) {
		memcpy(logged, now, sizeof(now));
		logged_aux = status.aux;
		fprintf(stderr, "DEBUG: CAPT: counters start=%u printing=%u shipped=%u printed=%u "
			"received=%u aux=0x%02x eng=0x%04x\n", now[0], now[1], now[2], now[3],
			status.page_received, status.aux, status.xstat_eng);
	}
	track_sheets(status.page_completed);
}

/*
 * Sheets that left the printer in this job, from the Printed counter.
 * The counter belongs to the printer's current job: the first read can still
 * show the previous job's total, and it restarts at 0 when a job starts or
 * after GoOnline. So count increases only, and take a drop as a restart.
 */
static int sheets_seen = -1;
static unsigned sheets_out;
static unsigned sheets_total;

static void report_sheets(void)
{
	if (sheets_total)
		fprintf(stderr, "INFO: %s %u/%u%s\n", TR("Pages printed:", "Đã in"),
			sheets_out < sheets_total ? sheets_out : sheets_total, sheets_total,
			TR("", " trang"));
	else
		fprintf(stderr, "INFO: %s %u\n", TR("Pages printed:", "Số trang đã in:"), sheets_out);
}

static void track_sheets(uint16_t printed)
{
	if (sheets_seen >= 0 && printed > sheets_seen) {
		while (sheets_seen < printed) {
			++sheets_seen;
			++sheets_out;
			fprintf(stderr, "PAGE: %u 1\n", sheets_out);
		}
		report_sheets();
	}
	sheets_seen = printed;
}

void capt_sheets_rebase(void)
{
	sheets_seen = 0;
}

void capt_sheets_expect(unsigned total)
{
	sheets_total = total;
	if (sheets_out)
		report_sheets();
}

unsigned capt_sheets_printed(void)
{
	return sheets_out;
}

static void download_status(uint16_t cmd)
{
	uint8_t buf[40] = {0};
	size_t size = sizeof(buf);
	capt_sendrecv(cmd, NULL, 0, buf, &size);
	decode_status(buf, size);
}

void capt_init_status(void)
{
	memset(&status, 0, sizeof(status));
}

const struct capt_status_s *capt_get_status(void)
{
	download_status(CAPT_GET_BASIC_STATUS);
	return &status;
}

const struct capt_status_s *capt_get_xstatus_only(void)
{
	download_status(CAPT_GET_EXTENDED_STATUS);
#ifdef DEBUG
	print_status();
#endif
	if (FLAG(&status, CAPT_FL_NEED_INPUT_STATUS)) {
		capt_sendrecv(CAPT_GET_INPUT_STATUS, NULL, 0, NULL, 0);
	}

	return &status;
}

const struct capt_status_s *capt_get_xstatus(void)
{
	/* Fix 8: GetBasicStatus first, then check byte-2 flags (protocol §2.4):
	 *   CAPT_FL2_XSTATUS_CHANGED (0x01) → call GetExtendedStatus
	 *   CAPT_FL2_NEED_INPUT_STATUS (0x02) → call GetInputStatus */
	download_status(CAPT_GET_BASIC_STATUS);
	if (FLAG(&status, CAPT_FL_XSTATUS_CHANGED))
		capt_get_xstatus_only();
	if (FLAG(&status, CAPT_FL_NEED_INPUT_STATUS))
		capt_sendrecv(CAPT_GET_INPUT_STATUS, NULL, 0, NULL, 0);
	return &status;
}

void capt_poll_wait(unsigned *attempts, const char *phase)
{
	if ((*attempts)++ >= CAPT_MAX_POLLS) {
		fprintf(stderr, "DEBUG: CAPT: timed out waiting for %s\n", phase);
		fprintf(stderr, "ERROR: %s\n", TR(
			"The printer did not respond in time. Check the paper, the cover and the printer lights, then resume the queue.",
			"Máy in không phản hồi kịp. Kiểm tra giấy, nắp máy và đèn báo trên máy in, rồi bấm Tiếp tục (Resume) trong hàng đợi in."));
		exit(1);
	}
	usleep(100000);
}

void capt_wait_ready(void)
{
	/* Fix 7: Poll GetBasicStatus; wait until CMD_BUSY (0x04) clears.
	 * CAPT_FL_CMD_BUSY = _FL(0,2) = 0x04 = CMD_BUSY per protocol §2.4.
	 * Before Phase 1 this was CAPT_FL_BUSY which mapped to ERROR_BIT (0x80)
	 * and was therefore waiting for errors to clear, not command completion. */
	unsigned attempts = 0;
	while (FLAG(capt_get_status(), CAPT_FL_CMD_BUSY))
		capt_poll_wait(&attempts, "command readiness");
}

void capt_wait_xready(void)
{
	unsigned attempts = 0;
	while (FLAG(capt_get_xstatus(), CAPT_FL_CMD_BUSY))
		capt_poll_wait(&attempts, "extended command readiness");
}

void capt_wait_xready_only(void)
{
	unsigned attempts = 0;
       while (FLAG(capt_get_xstatus_only(), CAPT_FL_CMD_BUSY))
               capt_poll_wait(&attempts, "extended command readiness");
}
