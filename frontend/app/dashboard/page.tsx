"use client";

import RefreshIcon from "@mui/icons-material/Refresh";
import Alert from "@mui/material/Alert";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Container from "@mui/material/Container";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useCallback, useEffect, useState } from "react";
import AppHeader from "../../components/AppHeader";
import ChangesTable from "../../components/ChangesTable";
import SummaryCards from "../../components/SummaryCards";
import { type Change, CHANGE_POLL_INTERVAL_MS, fetchChanges } from "../../lib/changes";

const timeFormatter = new Intl.DateTimeFormat(undefined, { timeStyle: "short" });

export default function DashboardPage() {
  const [changes, setChanges] = useState<Change[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastUpdated, setLastUpdated] = useState<Date | null>(null);
  const [repositoryId, setRepositoryId] = useState<number | undefined>();

  const loadChanges = useCallback(
    async (signal?: AbortSignal, targetRepositoryId?: number, background = false) => {
      if (!background) {
        setLoading(true);
        setError(null);
      }
      try {
        setChanges(await fetchChanges(targetRepositoryId, signal));
        setLastUpdated(new Date());
        setError(null);
      } catch (err) {
        if (signal?.aborted) {
          return;
        }
        setError(err instanceof Error ? err.message : "Unknown error");
      }
      if (!background) {
        setLoading(false);
      }
    },
    [],
  );

  useEffect(() => {
    const rawRepositoryId = new URLSearchParams(window.location.search).get("repository_id");
    const parsedRepositoryId = rawRepositoryId === null ? NaN : Number(rawRepositoryId);
    const selectedRepositoryId =
      Number.isSafeInteger(parsedRepositoryId) && parsedRepositoryId > 0
        ? parsedRepositoryId
        : undefined;
    setRepositoryId(selectedRepositoryId);

    const controller = new AbortController();
    void loadChanges(controller.signal, selectedRepositoryId);
    const interval = window.setInterval(() => {
      void loadChanges(controller.signal, selectedRepositoryId, true);
    }, CHANGE_POLL_INTERVAL_MS);
    return () => {
      controller.abort();
      window.clearInterval(interval);
    };
  }, [loadChanges]);

  return (
    <Box sx={{ minHeight: "100vh", bgcolor: "background.default" }}>
      <AppHeader />
      <Container component="main" maxWidth="xl" sx={{ py: 4 }}>
        <Stack spacing={3}>
          <Stack
            direction={{ xs: "column", sm: "row" }}
            spacing={2}
            sx={{ justifyContent: "space-between", alignItems: { sm: "flex-end" } }}
          >
            <Box>
              <Typography variant="h5" component="h2" sx={{ fontWeight: 600 }}>
                Code changes
              </Typography>
              <Typography variant="body2" color="text.secondary">
                Each commit is classified once by category and criticality. Analyze
                anything rated medium or high before release.
              </Typography>
            </Box>
            <Stack direction="row" spacing={2} sx={{ alignItems: "center", flexShrink: 0 }}>
              {lastUpdated ? (
                <Typography variant="caption" color="text.secondary" aria-live="polite">
                  Updated {timeFormatter.format(lastUpdated)}. Refreshes every 2 minutes.
                </Typography>
              ) : null}
              <Button
                variant="outlined"
                startIcon={<RefreshIcon />}
                onClick={() => void loadChanges(undefined, repositoryId)}
                disabled={loading}
              >
                Refresh
              </Button>
            </Stack>
          </Stack>

          {error ? (
            <Alert
              severity="error"
              action={
                <Button
                  color="inherit"
                  size="small"
                  onClick={() => void loadChanges(undefined, repositoryId)}
                >
                  Retry
                </Button>
              }
            >
              Could not load changes. {error}
            </Alert>
          ) : null}

          <SummaryCards changes={changes} loading={loading} />
          <ChangesTable changes={changes} loading={loading} repositoryId={repositoryId} />
        </Stack>
      </Container>
    </Box>
  );
}
