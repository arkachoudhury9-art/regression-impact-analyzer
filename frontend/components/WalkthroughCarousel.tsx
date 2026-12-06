"use client";

import KeyboardArrowLeftIcon from "@mui/icons-material/KeyboardArrowLeft";
import KeyboardArrowRightIcon from "@mui/icons-material/KeyboardArrowRight";
import CloseIcon from "@mui/icons-material/Close";
import FullscreenIcon from "@mui/icons-material/Fullscreen";
import Image from "next/image";
import Box from "@mui/material/Box";
import Dialog from "@mui/material/Dialog";
import DialogContent from "@mui/material/DialogContent";
import DialogTitle from "@mui/material/DialogTitle";
import IconButton from "@mui/material/IconButton";
import Paper from "@mui/material/Paper";
import Typography from "@mui/material/Typography";
import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import analysisImage from "../assets/images/analysis.png";
import dashboardImage from "../assets/images/dashboard.png";
import repoFormSuccessImage from "../assets/images/repo_form_success.png";
import repoForm2Image from "../assets/images/repo_form_2.png";
import type { StaticImageData } from "next/image";

type WalkthroughSlide =
  | { type: "video"; title: string; description: string; src: string; alt: string }
  | { type: "image"; title: string; description: string; src: StaticImageData; alt: string };

const slides: WalkthroughSlide[] = [
  {
    type: "video",
    title: "Watch the product demo",
    description:
      "See how the analyzer moves from repository setup to reviewing changes and understanding regression risks.",
    src: "/api/demo-video",
    alt: "Regression Impact Analyzer product demonstration",
  },
  {
    title: "Connect your repository",
    description:
      "Enter a GitHub repository URL, choose its branch, and add reference documents for extra project context.",
    type: "image",
    src: repoForm2Image,
    alt: "Repository setup form with repository details and branch selected",
  },
  {
    title: "Confirm your setup",
    description:
      "Review the repository and branch details, then see the next steps before opening your dashboard.",
    type: "image",
    src: repoFormSuccessImage,
    alt: "Repository setup confirmation dialog showing selected repository and next steps",
  },
  {
    title: "Review detected changes",
    description:
      "Browse changed files by category and criticality to quickly identify updates that may need attention.",
    type: "image",
    src: dashboardImage,
    alt: "Changes dashboard showing file updates, categories, and criticality levels",
  },
  {
    title: "Explore regression analysis",
    description:
      "Select changes to generate a focused analysis with a summary and potential regression risks.",
    type: "image",
    src: analysisImage,
    alt: "Regression analysis page with change summary and identified risks",
  },
];

export default function WalkthroughCarousel() {
  const [activeStep, setActiveStep] = useState(0);
  const [isVisible, setIsVisible] = useState(false);
  const [isHovered, setIsHovered] = useState(false);
  const [mediaDialogOpen, setMediaDialogOpen] = useState(false);
  const [videoPlaybackError, setVideoPlaybackError] = useState(false);
  const [videoStartTime, setVideoStartTime] = useState(0);
  const carouselRef = useRef<HTMLDivElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const dialogVideoRef = useRef<HTMLVideoElement>(null);
  const slide = slides[activeStep];
  const showPrevious = () =>
    setActiveStep((current) => (current - 1 + slides.length) % slides.length);
  const showNext = () => setActiveStep((current) => (current + 1) % slides.length);
  const openMediaDialog = () => {
    setVideoStartTime(slide.type === "video" ? videoRef.current?.currentTime ?? 0 : 0);
    setMediaDialogOpen(true);
  };
  const closeMediaDialog = () => {
    if (slide.type === "video") {
      const currentTime = dialogVideoRef.current?.currentTime;
      if (currentTime !== undefined && videoRef.current) {
        videoRef.current.currentTime = currentTime;
      }
    }
    setMediaDialogOpen(false);
  };
  const changeDialogSlide = (direction: -1 | 1) => {
    setVideoStartTime(0);
    setActiveStep((current) => (current + direction + slides.length) % slides.length);
  };
  const handleCarouselKeyDown = (event: KeyboardEvent<HTMLElement>) => {
    if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") {
      return;
    }

    const target = event.target;
    if (
      target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target instanceof HTMLSelectElement ||
      (target instanceof HTMLElement && target.isContentEditable)
    ) {
      return;
    }

    event.preventDefault();
    const direction = event.key === "ArrowLeft" ? -1 : 1;
    if (mediaDialogOpen) {
      changeDialogSlide(direction);
    } else {
      setActiveStep((current) => (current + direction + slides.length) % slides.length);
    }
  };

  useEffect(() => {
    const carousel = carouselRef.current;
    if (!carousel) {
      return;
    }

    const observer = new IntersectionObserver(
      ([entry]) => {
        setIsVisible(Boolean(entry?.isIntersecting && entry.intersectionRatio >= 0.6));
      },
      { threshold: [0, 0.6] },
    );
    observer.observe(carousel);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    if (activeStep !== 0) {
      setIsHovered(false);
    }
  }, [activeStep]);

  useEffect(() => {
    const video = videoRef.current;
    if (!video) {
      return;
    }

    if (activeStep === 0 && (isVisible || isHovered) && !mediaDialogOpen) {
      void video.play().then(
        () => setVideoPlaybackError(false),
        (error: unknown) => {
          if (!(error instanceof DOMException && error.name === "AbortError")) {
            setVideoPlaybackError(true);
          }
        },
      );
    } else {
      video.pause();
    }
  }, [activeStep, isHovered, isVisible, mediaDialogOpen]);

  useEffect(() => {
    if (mediaDialogOpen || slides[activeStep].type === "video") {
      return;
    }

    const timeout = window.setTimeout(() => {
      setActiveStep((current) => (current + 1) % slides.length);
    }, 5000);
    return () => window.clearTimeout(timeout);
  }, [activeStep, mediaDialogOpen]);

  return (
    <Box component="section" aria-labelledby="walkthrough-title">
      <Box sx={{ mb: 2.5 }}>
        <Typography id="walkthrough-title" variant="h5" component="h3" sx={{ fontWeight: 700 }}>
          Take a quick product tour
        </Typography>
        <Typography variant="body1" color="text.secondary" sx={{ mt: 0.5 }}>
          Follow the workflow from repository setup through regression analysis.
        </Typography>
      </Box>
      <Paper
        ref={carouselRef}
        variant="outlined"
        role="region"
        aria-roledescription="carousel"
        aria-label="Walkthrough carousel. Use the left and right arrow keys to navigate."
        tabIndex={0}
        onKeyDown={handleCarouselKeyDown}
        sx={{
          position: "relative",
          overflow: "hidden",
          borderRadius: 2.5,
          bgcolor: "rgba(0, 0, 0, 0.18)",
          backdropFilter: "blur(8px)",
        }}
      >
        <Box
          key={activeStep}
          role="group"
          aria-roledescription="slide"
          aria-label={`Step ${activeStep + 1} of ${slides.length}: ${slide.title}`}
          onMouseEnter={slide.type === "video" ? () => setIsHovered(true) : undefined}
          onMouseLeave={slide.type === "video" ? () => setIsHovered(false) : undefined}
          sx={{
            position: "relative",
            height: { xs: 360, sm: 440, md: 520 },
            animation: "walkthroughSlideIn 240ms ease-out",
            "@keyframes walkthroughSlideIn": {
              from: { opacity: 0, transform: "translateX(12px)" },
              to: { opacity: 1, transform: "translateX(0)" },
            },
            "@media (prefers-reduced-motion: reduce)": { animation: "none" },
          }}
        >
          {slide.type === "video" ? (
            <video
              ref={videoRef}
              src={slide.src}
              aria-label={slide.alt}
              role="button"
              tabIndex={0}
              muted
              playsInline
              preload="none"
              onEnded={showNext}
              onError={() => setVideoPlaybackError(true)}
              onLoadedMetadata={(event) => {
                event.currentTarget.playbackRate = 1.5;
              }}
              onClick={openMediaDialog}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  openMediaDialog();
                }
              }}
              style={{
                width: "100%",
                height: "100%",
                objectFit: "contain",
                backgroundColor: "transparent",
                cursor: "zoom-in",
              }}
            />
          ) : (
            <Box
              role="button"
              tabIndex={0}
              aria-label={`Open ${slide.title} image in full screen`}
              onClick={openMediaDialog}
              onKeyDown={(event) => {
                if (event.key === "Enter" || event.key === " ") {
                  event.preventDefault();
                  openMediaDialog();
                }
              }}
              sx={{
                position: "relative",
                width: "100%",
                height: "100%",
                cursor: "zoom-in",
              }}
            >
              <Image
                src={slide.src}
                alt={slide.alt}
                fill
                sizes="(max-width: 1200px) 100vw, 1200px"
                style={{ objectFit: "contain" }}
              />
            </Box>
          )}
          <Box
            aria-live="polite"
            sx={{
              position: "absolute",
              inset: "auto 0 0",
              px: { xs: 5, sm: 9 },
              pt: { xs: 5, sm: 7 },
              pb: { xs: 5, sm: 6 },
              color: "common.white",
              textAlign: "center",
              background:
                "linear-gradient(0deg, rgba(0,0,0,0.82) 0%, rgba(0,0,0,0.56) 58%, rgba(0,0,0,0) 100%)",
            }}
          >
            <Typography variant="overline" sx={{ fontWeight: 700, opacity: 0.85 }}>
              Step {activeStep + 1} of {slides.length}
            </Typography>
            <Typography variant="h5" component="h4" sx={{ mt: 0.25, fontWeight: 700 }}>
              {slide.title}
            </Typography>
            <Typography variant="body1" sx={{ mt: 0.75, mx: "auto", maxWidth: 760, opacity: 0.92 }}>
              {slide.description}
            </Typography>
          </Box>
          <IconButton
            onClick={showPrevious}
            aria-label="Previous walkthrough slide"
            sx={{
              position: "absolute",
              left: { xs: 1, sm: 2 },
              top: "50%",
              transform: "translateY(-50%)",
              color: "common.white",
              bgcolor: "rgba(0, 0, 0, 0.42)",
              "&:hover": { bgcolor: "rgba(0, 0, 0, 0.68)" },
            }}
          >
            <KeyboardArrowLeftIcon fontSize="large" />
          </IconButton>
          <IconButton
            onClick={showNext}
            aria-label="Next walkthrough slide"
            sx={{
              position: "absolute",
              right: { xs: 1, sm: 2 },
              top: "50%",
              transform: "translateY(-50%)",
              color: "common.white",
              bgcolor: "rgba(0, 0, 0, 0.42)",
              "&:hover": { bgcolor: "rgba(0, 0, 0, 0.68)" },
            }}
          >
            <KeyboardArrowRightIcon fontSize="large" />
          </IconButton>
          <IconButton
            onClick={openMediaDialog}
            aria-label={`Open ${slide.type === "video" ? "demo video" : "image"} in full screen`}
            sx={{
              position: "absolute",
              top: 2,
              right: 2,
              zIndex: 2,
              color: "common.white",
              bgcolor: "rgba(0, 0, 0, 0.42)",
              "&:hover": { bgcolor: "rgba(0, 0, 0, 0.68)" },
            }}
          >
            <FullscreenIcon />
          </IconButton>
          {slide.type === "video" && videoPlaybackError ? (
            <Typography
              role="alert"
              variant="body2"
              sx={{
                position: "absolute",
                top: 2,
                left: "50%",
                transform: "translateX(-50%)",
                zIndex: 2,
                px: 1.5,
                py: 0.75,
                borderRadius: 1,
                color: "common.white",
                bgcolor: "error.dark",
                textAlign: "center",
              }}
            >
              Video playback failed. Click the video to open the player.
            </Typography>
          ) : null}
          <Box
            sx={{
              position: "absolute",
              bottom: { xs: 1, sm: 1.5 },
              left: "50%",
              transform: "translateX(-50%)",
              display: "flex",
              gap: 1,
            }}
          >
            {slides.map((item, index) => (
              <Box
                key={item.title}
                component="button"
                type="button"
                aria-label={`Go to slide ${index + 1}: ${item.title}`}
                aria-current={index === activeStep ? "step" : undefined}
                onClick={() => setActiveStep(index)}
                sx={{
                  position: "relative",
                  width: 30,
                  height: 24,
                  p: 0,
                  border: 0,
                  borderRadius: 1,
                  cursor: "pointer",
                  bgcolor: "transparent",
                  "&::before": {
                    content: '""',
                    position: "absolute",
                    top: "50%",
                    left: "50%",
                    width: index === activeStep ? 30 : 22,
                    height: 4,
                    borderRadius: 2,
                    transform: "translate(-50%, -50%)",
                    bgcolor: index === activeStep ? "common.white" : "rgba(255,255,255,0.5)",
                    transition: "width 160ms ease, background-color 160ms ease",
                  },
                  "&:focus-visible": { outline: "2px solid white", outlineOffset: 3 },
                }}
              />
            ))}
          </Box>
        </Box>
      </Paper>
      <Dialog
        open={mediaDialogOpen}
        onClose={closeMediaDialog}
        onKeyDown={handleCarouselKeyDown}
        fullScreen
        aria-labelledby="walkthrough-media-title"
        slotProps={{
          paper: {
            sx: {
              display: "flex",
              flexDirection: "column",
              bgcolor: "rgba(0, 0, 0, 0.28)",
              backdropFilter: "blur(10px)",
              overflow: "hidden",
            },
          },
        }}
      >
        <DialogTitle
          id="walkthrough-media-title"
          sx={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexShrink: 0,
            color: "common.white",
          }}
        >
          {slide.title}
          <IconButton
            onClick={closeMediaDialog}
            aria-label="Close expanded media"
            color="inherit"
          >
            <CloseIcon />
          </IconButton>
        </DialogTitle>
        <DialogContent
          sx={{
            display: "flex",
            flexDirection: "column",
            flex: "1 1 auto",
            minHeight: 0,
            bgcolor: "transparent",
            p: 0,
            overflow: "hidden",
          }}
        >
          <Box
            sx={{
              position: "relative",
              display: "grid",
              flex: "1 1 0%",
              placeItems: "center",
              minHeight: 0,
              minWidth: 0,
              width: "100%",
              p: { xs: 1, sm: 2 },
              overflow: "hidden",
            }}
          >
            {slide.type === "video" ? (
              <video
                ref={dialogVideoRef}
                src={slide.src}
                aria-label={slide.alt}
                autoPlay
                controls
                muted
                playsInline
                onLoadedMetadata={(event) => {
                  event.currentTarget.playbackRate = 1.5;
                  event.currentTarget.currentTime = videoStartTime;
                }}
                onEnded={() => changeDialogSlide(1)}
                onError={() => setVideoPlaybackError(true)}
                style={{
                  display: "block",
                  width: "100%",
                  height: "100%",
                  maxWidth: "100%",
                  maxHeight: "100%",
                  objectFit: "contain",
                  backgroundColor: "transparent",
                }}
              />
            ) : (
              <Box sx={{ position: "relative", width: "100%", height: "100%" }}>
                <Image
                  src={slide.src}
                  alt={slide.alt}
                  fill
                  sizes="100vw"
                  style={{ objectFit: "contain" }}
                />
              </Box>
            )}
            <IconButton
              onClick={() => changeDialogSlide(-1)}
              aria-label="Previous walkthrough slide"
              sx={{
                position: "absolute",
                left: { xs: 1, sm: 2 },
                top: "50%",
                transform: "translateY(-50%)",
                color: "common.white",
                bgcolor: "rgba(0, 0, 0, 0.55)",
                "&:hover": { bgcolor: "rgba(0, 0, 0, 0.75)" },
              }}
            >
              <KeyboardArrowLeftIcon fontSize="large" />
            </IconButton>
            <IconButton
              onClick={() => changeDialogSlide(1)}
              aria-label="Next walkthrough slide"
              sx={{
                position: "absolute",
                right: { xs: 1, sm: 2 },
                top: "50%",
                transform: "translateY(-50%)",
                color: "common.white",
                bgcolor: "rgba(0, 0, 0, 0.55)",
                "&:hover": { bgcolor: "rgba(0, 0, 0, 0.75)" },
              }}
            >
              <KeyboardArrowRightIcon fontSize="large" />
            </IconButton>
          </Box>
          <Typography
            variant="body1"
            sx={{
              flexShrink: 0,
              px: { xs: 2, sm: 4 },
              py: { xs: 1.5, sm: 2 },
              color: "#fff",
              textAlign: "center",
              bgcolor: "transparent",
            }}
          >
            {slide.description}
          </Typography>
        </DialogContent>
      </Dialog>
    </Box>
  );
}
