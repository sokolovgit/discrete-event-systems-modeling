import java.io.File;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import ua.stetsenkoinna.libnet.NetLibrary;
import ua.stetsenkoinna.petriobj.PetriObjModel;
import ua.stetsenkoinna.petriobj.PetriSim;

/** П.1: мережа масового обслуговування з чотирьох СМО як Петрі-об'єктна модель. */
public class Part1 {
    static double TIME = 100_000;
    static int REPS = 20;
    static final double[] SERVICE = {0.6, 0.3, 0.4, 0.1};
    static final int[] CHANNELS = {1, 1, 1, 2};
    static final double[] QUEUE_ANALYTIC = {1.786, 0.003, 0.004, 0.00001};
    static final double[] LOAD_ANALYTIC = {0.714, 0.054, 0.062, 0.036};

    static Spec spec() throws Exception {
        Spec s = new Spec("Мережа МО");
        int gen = s.add("Генератор", NetLibrary.CreateNetGenerator(2.0));
        int[] smo = new int[4];
        for (int i = 0; i < 4; i++) {
            String name = "СМО" + (i + 1);
            smo[i] = s.add(name,
                NetLibrary.CreateNetSMOwithoutQueue(CHANNELS[i], SERVICE[i], name));
        }
        int fork = s.add("Розгалуження", NetLibrary.CreateNetFork(0.15, 0.13, 0.30));

        // СМО: P1 – черга, P2 – вільні канали, P3 – вихід;
        // розгалуження: P1 – вхід, P2–P4 – у СМО2–4, P5 – вихід
        s.share(gen, "P2", smo[0], "P1");
        s.share(smo[0], "P3", fork, "P1");
        for (int k = 1; k <= 3; k++) {
            s.share(fork, "P" + (k + 1), smo[k], "P1");
            s.share(smo[k], "P3", smo[0], "P1");
        }
        return s;
    }

    static double[] xy(double x, double y) {
        return new double[] {x, y};
    }

    static Map<String, Double> run() {
        try {
            PetriObjModel model = spec().model();
            model.go(TIME);
            List<PetriSim> objs = model.getListObj();
            Map<String, Double> m = new LinkedHashMap<>();
            for (int i = 0; i < 4; i++) {
                PetriSim smo = objs.get(i + 1);
                m.put("queue" + (i + 1), smo.getNet().getListP()[0].getMean());
                m.put("load" + (i + 1), smo.getNet().getListT()[0].getMean());
            }
            m.put("throughput", objs.get(5).getNet().getListP()[4].getMark() / TIME);
            return m;
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
    }

    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.ROOT);
        if (args.length == 2) {
            TIME = Double.parseDouble(args[0]);
            REPS = Integer.parseInt(args[1]);
        }
        var est = Stats.replicate(REPS, Part1::run);
        System.out.printf("Мережа МО: %d прогонів по %.0f од. часу%n%n", REPS, TIME);
        System.out.printf("%-5s %-22s %-10s %-24s %-8s%n", "СМО", "черга (модель)", "аналітика", "зайняті канали (модель)", "аналітика");
        for (int i = 1; i <= 4; i++) {
            System.out.printf("%-5d %-22s %-10.5f %-24s %-8.3f%n", i,
                est.get("queue" + i).show("%.4f"), QUEUE_ANALYTIC[i - 1],
                est.get("load" + i).show("%.4f"), LOAD_ANALYTIC[i - 1]);
        }
        System.out.printf("%nвихід із мережі: %s за од. часу (надходить 0,5)%n", est.get("throughput").show("%.4f"));

        Map<String, Object> json = new LinkedHashMap<>();
        json.put("time", TIME);
        json.put("reps", REPS);
        json.put("model", est);
        json.put("queue_analytic", List.of(QUEUE_ANALYTIC[0], QUEUE_ANALYTIC[1], QUEUE_ANALYTIC[2], QUEUE_ANALYTIC[3]));
        json.put("load_analytic", List.of(LOAD_ANALYTIC[0], LOAD_ANALYTIC[1], LOAD_ANALYTIC[2], LOAD_ANALYTIC[3]));
        Stats.save("part1.json", json);
        spec().saveStructure("part1_structure.json");
        Spec.resetCounters();
        Spec.exportNet(NetLibrary.CreateNetGenerator(2.0),
            Map.of("P1", xy(40, 70), "T1", xy(160, 70), "P2", xy(280, 70)), new File("out/part1_class_generator.pnml"));
        Spec.resetCounters();
        Spec.exportNet(NetLibrary.CreateNetSMOwithoutQueue(1, 0.6, "1"),
            Map.of("P1", xy(40, 70), "T1", xy(160, 70), "P2", xy(40, 210), "P3", xy(280, 70)),
            new File("out/part1_class_smo.pnml"));
        Spec.resetCounters();
        Spec.exportNet(NetLibrary.CreateNetFork(0.15, 0.13, 0.30), Map.of(
                "P1", xy(40, 200), "T1", xy(200, 20), "T2", xy(200, 140), "T3", xy(200, 260), "T4", xy(200, 380),
                "P2", xy(330, 20), "P3", xy(330, 140), "P4", xy(330, 260), "P5", xy(330, 380)),
            new File("out/part1_class_fork.pnml"));
    }
}
