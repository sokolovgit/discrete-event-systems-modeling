import java.io.File;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.Map;
import ua.stetsenkoinna.petriobj.ArcIn;
import ua.stetsenkoinna.petriobj.ArcOut;
import ua.stetsenkoinna.petriobj.PetriNet;
import ua.stetsenkoinna.petriobj.PetriP;
import ua.stetsenkoinna.petriobj.PetriT;

/** Мережа Петрі-об'єкта разом із координатами елементів для рисунка. */
public final class Net {
    final String name;
    final ArrayList<PetriP> places = new ArrayList<>();
    final ArrayList<PetriT> transitions = new ArrayList<>();
    final ArrayList<ArcIn> in = new ArrayList<>();
    final ArrayList<ArcOut> out = new ArrayList<>();
    final Map<String, double[]> layout = new HashMap<>();

    Net(String name) {
        this.name = name;
    }

    PetriP place(String name, int mark, double x, double y) {
        PetriP p = new PetriP(name, mark);
        places.add(p);
        layout.put(name, new double[] {x, y});
        return p;
    }

    PetriT transition(String name, double delay, double x, double y) {
        PetriT t = new PetriT(name, delay);
        transitions.add(t);
        layout.put(name, new double[] {x, y});
        return t;
    }

    /** Перехід з випадковою затримкою: exp(mean), unif(mean ± dev), norm(mean, dev). */
    PetriT transition(String name, String dist, double mean, double dev, double x, double y) {
        PetriT t = transition(name, mean, x, y);
        t.setDistribution(dist, mean);
        t.setParamDeviation(dev);
        return t;
    }

    void arc(PetriP p, PetriT t) {
        arc(p, t, 1);
    }

    void arc(PetriP p, PetriT t, int k) {
        in.add(new ArcIn(p, t, k));
    }

    void arc(PetriT t, PetriP p) {
        arc(t, p, 1);
    }

    void arc(PetriT t, PetriP p, int k) {
        out.add(new ArcOut(t, p, k));
    }

    /** Інформаційна дуга: умову перевіряє, маркерів не забирає. */
    void info(PetriP p, PetriT t, int k) {
        ArcIn a = new ArcIn(p, t, k);
        a.setInf(true);
        in.add(a);
    }

    /** Мережа окремо, без інших об'єктів моделі, – для рисунка класу Петрі-об'єкта. */
    void export(File file) throws Exception {
        Spec.exportNet(build(), layout, file);
    }

    PetriNet build() {
        try {
            return new PetriNet(name, places, transitions, in, out);
        } catch (Exception e) {
            throw new IllegalStateException(name, e);
        }
    }
}
