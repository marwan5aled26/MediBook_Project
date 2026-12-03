package medibook;

import com.google.gson.annotations.SerializedName;

public class Doctor {
    @SerializedName("doctor_id")
    private int doctorId;
    private String name;
    private String specialty;
    @SerializedName("consultation_fee")
    private double consultationFee;
    private String room;

    public int getDoctorId() { return doctorId; }
    public String getName() { return name; }
    public String getSpecialty() { return specialty; }
    public double getConsultationFee() { return consultationFee; }
    public String getRoom() { return room; }
}
