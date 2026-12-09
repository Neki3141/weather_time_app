#pragma once
#include "DisplayData.h"

// Parse a contract-v1 JSON body. Returns true and fills `out` only on success;
// on failure `out` is left untouched.
bool parseDisplayJson(const char* json, DisplayData& out);
