class CrashCollisionDetector {
    constructor(onCrashBitPulse, onRadarRangeDetect) {
        // Central definition for directions and bit values (change here only)
        this.directionBits = {
            Front: 17,
            Left: 18,
            Right: 20,
            Rear: 24
        };
        this.rangeValueMapping = {
            0: "No",
            1: "Yes",
            2: "NA"
        };

        // Always use side_list for loops to avoid duplication
        this.side_list = Object.keys(this.directionBits);
        
        // State for crash detection (initialized for all sides)
        this.isCrashing = Object.fromEntries(this.side_list.map(side => [side, false]));
        
        // For radar/range checking
        this.defaultRangeValue = 2; // NA
        this.rangeDetectState = Object.fromEntries(this.side_list.map(side => [side, this.defaultRangeValue]));
        this.rangeNAReset = false;
        this.rangeTimer = null;
        this.rangeNAActivated = false; // Only NA once after load
        this.naTimerDone = false;
        this.trigger_detect_side = this.rangeValueMapping[2];
        
        // Pulse and callback configs
        this.pulseDuration = 100;             
        this.last_sent_crash_status = null;
        this.last_sent_warning_status = null;
    }

    processCollision(status, distances) {
        if (status === 'crash') {
            for (const side of this.side_list) {
                if (distances[side] !== undefined && distances[side] <= 0) {
                    this.trigger_detect_side = side;
                    if (!this.isCrashing[side]) {
                        this.triggerCrashBit(side);
                        this.isCrashing[side] = true;
                    }
                } else {
                    this.isCrashing[side] = false;
                }
            }
        } else {
            // Reset all sides if not crashing
            for (const side of this.side_list) {
                this.isCrashing[side] = false;
            }
        }
    }

    processCheckingInRange(status, distances) {
        // Show NA only once after load for all sides, for 2 seconds
        if (!this.rangeNAActivated && !this.naTimerDone) {
            this.rangeNAActivated = true;
            for (const side of this.side_list) {
                this.rangeDetectState[side] = this.defaultRangeValue;
                if (this.onRadarRangeDetect)
                    this.onRadarRangeDetect(side, this.defaultRangeValue, false);
            }
            this.rangeTimer = setTimeout(() => {
                this.naTimerDone = true;
            }, 2000);
            return;
        }
        if (!this.naTimerDone) return; // Wait until NA timer done

        // After NA, only do detection 0/1 for each side
        this.triggerRangeDetect(status, distances);
    }

    triggerCrashBit(side) {
        const bit = this.directionBits[side];
        if (this.onCrashBitPulse) this.onCrashBitPulse(bit, true);
        setTimeout(() => {
            if (this.onCrashBitPulse) this.onCrashBitPulse(bit, false);
        }, this.pulseDuration);
    }

    triggerRangeDetect(status, distances) {
        for (const side of this.side_list) {
            let val = 0; // safe
            if (distances[side] !== undefined && status === 'close' && distances[side] > 0) {
                val = 1; // close
            }
            if (this.rangeDetectState[side] !== val) {
                this.rangeDetectState[side] = val;
                if (this.onRadarRangeDetect)
                    this.onRadarRangeDetect(side, val, true);
            }
        }
    }
}
