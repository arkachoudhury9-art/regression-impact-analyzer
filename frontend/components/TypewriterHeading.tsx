"use client";

import Box from "@mui/material/Box";
import Typography from "@mui/material/Typography";
import { useEffect, useState } from "react";

const HEADING_TEXT = "Know the impact of every code change.";

export default function TypewriterHeading() {
  const [visibleCharacterCount, setVisibleCharacterCount] = useState(0);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setVisibleCharacterCount(HEADING_TEXT.length);
      return;
    }

    let characterCount = 0;
    const interval = window.setInterval(() => {
      characterCount += 1;
      setVisibleCharacterCount(characterCount);
      if (characterCount >= HEADING_TEXT.length) {
        window.clearInterval(interval);
      }
    }, 45);

    return () => window.clearInterval(interval);
  }, []);

  return (
    <Typography
      variant="h2"
      component="h2"
      aria-label={HEADING_TEXT}
      sx={{
        mt: 1,
        fontSize: { xs: "2.25rem", sm: "3.25rem" },
        lineHeight: 1.1,
        fontWeight: 700,
        letterSpacing: "-0.04em",
      }}
    >
      <Box component="span" aria-hidden="true">
        {HEADING_TEXT.slice(0, visibleCharacterCount)}
        {visibleCharacterCount < HEADING_TEXT.length ? (
          <Box
            component="span"
            sx={{
              display: "inline-block",
              width: "0.07em",
              height: "0.82em",
              ml: "0.08em",
              verticalAlign: "-0.05em",
              bgcolor: "currentColor",
              animation: "typewriterCursorBlink 0.8s steps(1, end) infinite",
              "@keyframes typewriterCursorBlink": {
                "50%": { opacity: 0 },
              },
            }}
          />
        ) : null}
      </Box>
    </Typography>
  );
}
