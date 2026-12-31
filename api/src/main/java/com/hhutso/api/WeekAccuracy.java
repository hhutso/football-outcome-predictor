package com.hhutso.api;

// How many of a week's picks were right so far. played counts only finished games with a winner.
public record WeekAccuracy(int correct, int played) {
}
