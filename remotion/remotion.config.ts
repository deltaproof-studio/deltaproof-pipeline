import { Config } from '@remotion/cli/config';

// Hardened for 8 GB RAM laptops (Samsung Galaxy Book 2) & CI runners
Config.setVideoImageFormat('jpeg');
Config.setOverwriteOutput(true);
Config.setConcurrency(Number(process.env.REMOTION_CONCURRENCY || 1));
