import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.stream.Collectors;
import ua.stetsenkoinna.petriobj.FiringPhase;
import ua.stetsenkoinna.petriobj.PetriNet;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriSim;
import ua.stetsenkoinna.petriobj.PetriT;
import ua.stetsenkoinna.pnml.PnmlParser;

/**
 * Покроковий стан мережі алгоритмом PetriSim: S(t0) = (D⁻)^m S, далі S⁺ = D⁺ S і S = (D⁻)^m S⁺.
 * Аргументи: файл .pnml, кількість подій. Друкує маркування M, списки подій E_T,
 * а для кожного входу маркерів – перехід і згенеровану затримку.
 */
public class Trace {
    public static void main(String[] args) throws Exception {
        Locale.setDefault(Locale.ROOT);
        PetriNet net = new PnmlParser().parse(new File(args[0]));
        int events = Integer.parseInt(args[1]);
        PetriSim sim = new PetriSim(net);
        sim.setSimulationTime(1e9);
        List<String> fired = new ArrayList<>();
        sim.setFiringListener((phase, t, time) -> {
            if (phase == FiringPhase.AFTER_ACT_IN) {
                double out = t.getTimeOut().get(t.getTimeOut().size() - 1);
                fired.add(String.format("in %s delay=%.4f", t.getName(), out - time));
            } else if (phase == FiringPhase.AFTER_ACT_OUT) {
                fired.add("out " + t.getName());
            }
        });

        System.out.println("places: " + Arrays.stream(net.getListP()).map(PetriP::getName).collect(Collectors.joining(" | ")));
        System.out.println("transitions: " + Arrays.stream(net.getListT()).map(PetriT::getName).collect(Collectors.joining(" | ")));
        sim.input();
        print("S", 0.0, net, fired);
        for (int n = 1; n <= events; n++) {
            double t = sim.getTimeMin();
            sim.setTimeCurr(t);
            sim.output();
            print("S+", t, net, fired);
            sim.input();
            print("S", t, net, fired);
        }
    }

    static void print(String kind, double time, PetriNet net, List<String> fired) {
        String m = Arrays.stream(net.getListP()).map(p -> String.valueOf(p.getMark())).collect(Collectors.joining(" "));
        String e = Arrays.stream(net.getListT()).map(t -> t.getBuffer() == 0 ? "{inf}" : t.getTimeOut().stream()
                .map(x -> String.format("%.4f", x)).collect(Collectors.joining(",", "{", "}")))
                .collect(Collectors.joining(" "));
        System.out.printf("%s(%.4f) M=[%s] E=[%s] %s%n", kind, time, m, e, fired);
        fired.clear();
    }
}
