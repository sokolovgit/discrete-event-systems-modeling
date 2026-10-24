import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Supplier;

/** Середнє і 95 % довірчий інтервал за серією прогонів, запис результатів у JSON. */
public final class Stats {
    private Stats() {}

    public record Estimate(double mean, double half) {
        public String show(String fmt) {
            return String.format(Locale.ROOT, fmt + " ± " + fmt, mean, half);
        }
    }

    public static Estimate of(double[] xs) {
        double mean = 0;
        for (double x : xs) mean += x;
        mean /= xs.length;
        double ss = 0;
        for (double x : xs) ss += (x - mean) * (x - mean);
        double sd = xs.length > 1 ? Math.sqrt(ss / (xs.length - 1)) : 0;
        return new Estimate(mean, student(xs.length - 1) * sd / Math.sqrt(xs.length));
    }

    public static Map<String, Estimate> replicate(int reps, Supplier<Map<String, Double>> run) {
        Map<String, double[]> samples = new LinkedHashMap<>();
        for (int r = 0; r < reps; r++) {
            for (var e : run.get().entrySet()) {
                samples.computeIfAbsent(e.getKey(), k -> new double[reps])[r] = e.getValue();
            }
        }
        Map<String, Estimate> result = new LinkedHashMap<>();
        samples.forEach((k, xs) -> result.put(k, of(xs)));
        return result;
    }

    private static double student(int df) {
        // t(0,975) для малих df, далі нормальне наближення
        double[] t = {12.706, 4.303, 3.182, 2.776, 2.571, 2.447, 2.365, 2.306, 2.262, 2.228,
            2.201, 2.179, 2.160, 2.145, 2.131, 2.120, 2.110, 2.101, 2.093, 2.086,
            2.080, 2.074, 2.069, 2.064, 2.060, 2.056, 2.052, 2.048, 2.045, 2.042};
        if (df < 1) return 0;
        return df <= t.length ? t[df - 1] : 1.960 + 2.4 / df;
    }

    public static String json(Object o) {
        if (o instanceof Estimate e) return String.format(Locale.ROOT, "[%.6g,%.6g]", e.mean, e.half);
        if (o instanceof Number n) return String.format(Locale.ROOT, "%.6g", n.doubleValue());
        if (o instanceof String s) return '"' + s + '"';
        if (o instanceof Map<?, ?> m) {
            StringBuilder b = new StringBuilder("{");
            for (var e : m.entrySet()) {
                if (b.length() > 1) b.append(',');
                b.append('"').append(e.getKey()).append("\":").append(json(e.getValue()));
            }
            return b.append('}').toString();
        }
        if (o instanceof List<?> l) {
            StringBuilder b = new StringBuilder("[");
            for (Object x : l) {
                if (b.length() > 1) b.append(',');
                b.append(json(x));
            }
            return b.append(']').toString();
        }
        throw new IllegalArgumentException(String.valueOf(o));
    }

    public static void save(String file, Object o) throws IOException {
        Path p = Path.of("out", file);
        Files.writeString(p, json(o) + "\n");
    }
}
